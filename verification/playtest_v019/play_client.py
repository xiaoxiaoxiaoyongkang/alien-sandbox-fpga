"""Send QA key/tick requests and draw a labelled material-memory debug view."""
from pathlib import Path
import argparse,json,urllib.request,os
from PIL import Image,ImageDraw
ROOT=Path(__file__).resolve().parents[2];WORK=ROOT/os.environ.get('AS_PLAY_WORK','build/playtest_v019')
def call(op,**kwargs):
 req=urllib.request.Request('http://127.0.0.1:'+os.environ.get('AS_PLAY_PORT','19218'),data=json.dumps({'op':op,**kwargs}).encode(),headers={'Content-Type':'application/json'})
 with urllib.request.urlopen(req,timeout=600) as r:return json.load(r)
def overview(name,state):
 values=[int(x,16)&15 for x in (WORK/(name+'.hex')).read_text().split()]
 scale=6;colors={0:'#10172b',1:'#686b7e',2:'#45d9ff',3:'#ddb264',4:'#167fac',5:'#ff511c',6:'#919cb3',7:'#ffde58',8:'#8e5c36',9:'#e7a74d'}
 im=Image.new('RGB',(1000,688),'#07101d');d=ImageDraw.Draw(im)
 for row in range(104):
  for col in range(160):d.rectangle((32+col*scale,40+row*scale,31+(col+1)*scale,39+(row+1)*scale),fill=colors[values[row*160+col]])
 for row in range(0,104,10):d.text((4,40+row*scale),str(row),fill='white');d.line((32,40+row*scale,992,40+row*scale),fill='#263346')
 for col in range(0,160,10):d.text((32+col*scale,26),str(col),fill='white')
 x=32+state['px']*3;y=40+state['py']*3
 d.rectangle((x,y,x+23,y+41),outline='#ff54e9',width=3)
 d.text((3,3),'RTL MATERIAL DEBUG VIEW (not VGA): '+str({k:state[k] for k in ['px','py','health','oxygen','fuel','bank','ore','seconds','mode']}),fill='white')
 im.save(WORK/(name+'.png'))
if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('op');p.add_argument('arg',nargs='?',default='');p.add_argument('keys',nargs='?',default='');a=p.parse_args()
 kw={'n':int(a.arg),'keys':a.keys} if a.op=='step' else {'keys':a.arg} if a.op=='key' else {'layout':int(a.arg or 0)} if a.op=='new' else {'name':a.arg or 'current'} if a.op=='map' else {}
 state=call(a.op,**kw)
 if a.op=='map':overview(kw['name'],state)
 print(json.dumps(state))
