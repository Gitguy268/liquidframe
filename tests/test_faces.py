"""Face details, covers and blur, with stand-in detections so no model is needed."""
import json,sqlite3
import numpy as np,pytest
from PIL import Image
from openphoto import store,catalog,library,imaging,intelligence,models

BOX=[.4,.3,.2,.3]

def add_face(asset,person='p1',box=BOX,quality=None,**values):
    if not store.one('SELECT id FROM people WHERE id=?',(person,)):store.execute('INSERT INTO people(id,name,created) VALUES(?,?,?)',(person,'Ada',store.now()))
    i=store.uid();store.execute('INSERT INTO faces(id,asset_id,revision,person_id,box,vector,quality,confirmed) VALUES(?,?,?,?,?,?,?,1)',(i,asset['id'],asset['revision'],person,json.dumps(box),np.zeros(128,np.float32).tobytes(),quality));return i

@pytest.fixture
def second(asset,photo,ctx):
    Image.new('RGB',(96,64),(20,90,40)).save(photo.parent/'autumn.png');library.scan({'root_id':asset['root_id']},ctx)
    return store.get_asset(store.one('SELECT id FROM assets WHERE id!=?',(asset['id'],))['id'])

@pytest.fixture
def details(monkeypatch):
    monkeypatch.setattr(models,'ensure',lambda *a,**k:None)
    monkeypatch.setattr(models,'face_details',lambda pixels:[{'box':[.41,.31,.2,.3],'emotion':'happy','quality':.8,'eyes_open':.1},{'box':[0,0,.1,.1],'emotion':'sad','quality':.2,'eyes_open':.9}])

def test_migration_from_version_3_keeps_faces(asset):
    face=add_face(asset)
    with store.db() as c:
        for column in ['emotion','quality','eyes_open']:c.execute('ALTER TABLE faces DROP COLUMN '+column)
        c.execute('PRAGMA user_version=3')
    store.init()
    row=store.one('SELECT * FROM faces WHERE id=?',(face,));assert row['person_id']=='p1' and row['emotion'] is None
    assert list((store.data()/'backups').glob('catalog-schema-3-*.sqlite3'))

def test_details_describe_faces_without_regrouping(asset,ctx,details,monkeypatch):
    face=add_face(asset);before=store.rows('SELECT id,person_id,box,confirmed FROM faces')
    with store.db() as c:
        c.execute('CREATE TABLE IF NOT EXISTS analysis_state(asset_id TEXT,kind TEXT,revision INTEGER,PRIMARY KEY(asset_id,kind))')
        c.execute("INSERT INTO analysis_state VALUES(?,'people',?)",(asset['id'],asset['revision']))
    monkeypatch.setattr(models,'faces',lambda pixels:pytest.fail('People were grouped again.'))
    assert not intelligence.analyze({'kinds':['face_details']},ctx)['errors']
    assert store.rows('SELECT id,person_id,box,confirmed FROM faces')==before
    row=store.one('SELECT emotion,quality,eyes_open FROM faces WHERE id=?',(face,));assert (row['emotion'],row['quality'],row['eyes_open'])==('happy',.8,.1)

def test_expression_and_eyes_filters(asset,second):
    face=add_face(asset);store.execute("UPDATE faces SET emotion='happy',eyes_open=.1 WHERE id=?",(face,))
    def ids(field,op,value):return [a['id'] for a in catalog.query({'conditions':[{'field':field,'operator':op,'value':value}]})['assets']]
    assert ids('expression','is','Happy')==[asset['id']] and ids('expression','is_not','happy')==[second['id']]
    assert ids('eyes','is','closed')==[asset['id']] and ids('eyes','is','open')==[]
    with pytest.raises(ValueError):ids('expression','contains','hap')
    with pytest.raises(ValueError):ids('eyes','is','1 OR 1=1')
    store.execute('UPDATE faces SET rejected=1');assert ids('expression','is','happy')==[]

def test_cover_prefers_choice_then_best_visible_face(asset,second):
    add_face(asset,quality=.3);add_face(second,quality=.9)
    cover=lambda:catalog.people()[0]['cover']
    assert cover()==second['id']
    store.execute('UPDATE assets SET hidden=1 WHERE id=?',(second['id'],));assert cover()==asset['id']
    store.execute('UPDATE faces SET quality=NULL');assert cover()==asset['id']
    with store.db() as c:c.execute('UPDATE assets SET hidden=0');c.execute('UPDATE faces SET quality=.5');c.execute("UPDATE people SET cover_id=?",(asset['id'],))
    assert cover()==asset['id']

def test_blur_strokes_cover_detected_and_marked_faces(asset,monkeypatch):
    monkeypatch.setattr(models,'installed',lambda key:True);monkeypatch.setattr(models,'faces',lambda pixels:[(BOX,None)])
    add_face(asset,box=[.42,.32,.2,.3]);add_face(asset,box=[0,0,.2,.2])
    strokes=intelligence.face_blur_strokes(asset,{});assert len(strokes)==2
    mask=imaging.paint_mask(strokes[:1],960,640);x,y,w,h=BOX
    assert mask[int(y*640)+4:int((y+h)*640)-4,int((x+w/2)*960)].min()==1 and mask[int((y+h/2)*640),int(x*960)+4:int((x+w)*960)-4].min()==1

def test_blur_strokes_look_at_the_stage_they_edit(asset,monkeypatch):
    seen=[];monkeypatch.setattr(models,'installed',lambda key:True);monkeypatch.setattr(models,'faces',lambda pixels:seen.append(pixels.shape) or [])
    imaging.from_array(np.zeros((30,40,3),np.uint8)).write_to_file(str(store.data()/'results'/('a'*32+'.tif')))
    intelligence.face_blur_strokes(asset,{'adjustments':{'crop':[0,0,.5,.5]}})
    add_face(asset);strokes=intelligence.face_blur_strokes(asset,{'adjustments':{'crop':[0,0,.5,.5]},'operations':[{'tool':'enhance','result':'a'*32+'.tif','adjustments':{'crop':[0,0,.5,.5]}}]})
    assert seen==[(64,96,3),(30,40,3)] and strokes==[]

@pytest.mark.parametrize('mode',['clone','red_eye','blur','pixelate','face'])
def test_many_retouch_strokes_render_on_a_large_jpeg(tmp_path,mode):
    path=tmp_path/'large.jpg';Image.effect_noise((1200,800),60).convert('RGB').save(path)
    out=imaging.array(imaging.render(path,{'adjustments':{'advanced':{'retouch':[{'mode':mode,'points':[[.05+.07*i,.6]],'radius':.05,'source':[.5,.1]} for i in range(8)]}}})[0])
    assert out.shape==(800,1200,3)

def test_face_blur_strength_follows_face_size():
    # Wide stripes stand for the features of a close-up, which the fixed-strength brush leaves visible.
    pixels=np.zeros((400,600,3),np.float32);pixels[:,np.arange(600)//40%2==1]=1
    im=imaging.from_array(pixels,linear=True)
    def contrast(mode):
        out,_=imaging.manual(im,None,{'advanced':{'retouch':[{'mode':mode,'points':[[.5,.5]],'radius':.45,'feather':0}]}})
        return np.ptp(np.frombuffer(out.write_to_memory(),np.float32).reshape(pixels.shape)[200,250:350,0])
    assert contrast('face')<contrast('blur')/2
