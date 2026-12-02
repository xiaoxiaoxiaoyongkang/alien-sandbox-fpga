"""Six-page Chinese player manual from actual, independently checked RTL PNGs.
Run with a Python containing reportlab; fonts are embedded, no board is opened.
Map numbers are PDF vector annotations; the underlying PNGs are not modified.
"""
from pathlib import Path
import argparse,hashlib,json
from reportlab.pdfgen import canvas
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib import colors
from reportlab.platypus import Paragraph,Table,TableStyle
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

ROOT=Path(__file__).resolve().parents[1];R=ROOT/'build/reports'
W,H=A4;M=42;CW=W-2*M
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()

def main():
 ap=argparse.ArgumentParser();ap.add_argument('--draft',action='store_true');ap.add_argument('--font',type=Path,default=Path('C:/Windows/Fonts/simhei.ttf'));a=ap.parse_args()
 version=json.loads((ROOT/'project.json').read_text())['version']
 assert version=='0.19'
 frames=['fixture_map_a','fixture_map_b','fixture_ship_cargo','fixture_refilled']
 if not a.draft:
  validation=json.loads((R/'validation.json').read_text(encoding='utf-8'))
  assert validation['version']==version and validation['passed']
  assert len([x for x in validation['captures'].values() if isinstance(x,dict)])==24
  assert all(validation['captures'][n]['native_reference']['pixels']==307200 for n in frames)
  before=json.loads((R/'fixture_ship_cargo_state.json').read_text());after=json.loads((R/'fixture_refilled_state.json').read_text())
  assert before['fuel']==4 and ((before['run_stats']>>4)&15)==0 and before['oxygen']==40
  assert after['fuel']==0 and ((after['run_stats']>>4)&15)==4 and all(after[n]==100 for n in ['oxygen','energy','health'])
 target=ROOT/'build/manual_v019/draft.pdf' if a.draft else ROOT/'游戏说明书.pdf'
 target.parent.mkdir(parents=True,exist_ok=True)
 pdfmetrics.registerFont(TTFont('ManualCN',str(a.font)))
 pdfmetrics.registerFontFamily('ManualCN',normal='ManualCN',bold='ManualCN',italic='ManualCN',boldItalic='ManualCN')
 c=canvas.Canvas(str(target),pagesize=A4,pageCompression=1)
 c.setTitle('异星沙盒 v0.19 中文游戏说明书');c.setAuthor('Alien Sandbox project')
 body=ParagraphStyle('body',fontName='ManualCN',fontSize=10.5,leading=15.5,wordWrap='CJK',spaceAfter=5)
 used=[];page=0
 def p(text,y,size=10.5,leading=None):
  st=ParagraphStyle('p',parent=body,fontSize=size,leading=leading or size*1.45)
  item=Paragraph(text,st);_,height=item.wrap(CW,800)
  assert y-height>=M,('text below page',page,text)
  item.drawOn(c,M,y-height);return y-height-7
 def start(title):
  nonlocal page
  if page:c.showPage()
  page+=1;c.setFillColor(colors.HexColor('#52606b'));c.setFont('ManualCN',9)
  c.drawString(M,H-28,'异星沙盒  /  单人三次下潜  /  v0.19'+('  排版草稿' if a.draft else ''))
  c.drawRightString(W-M,24,f'{page} / 6')
  c.setFillColor(colors.black);c.setFont('ManualCN',21);c.drawString(M,H-67,title)
  return H-87
 def table(rows,widths,y,size=10.2):
  st=ParagraphStyle('cell',parent=body,fontSize=size,leading=size*1.4)
  data=[[Paragraph(str(v),st) for v in row] for row in rows]
  t=Table(data,colWidths=widths,hAlign='LEFT')
  t.setStyle(TableStyle([('BACKGROUND',(0,0),(-1,0),colors.HexColor('#e5edf2')),('VALIGN',(0,0),(-1,-1),'TOP'),
   ('LINEBELOW',(0,0),(-1,0),.6,colors.HexColor('#aab9c4')),('LINEBELOW',(0,1),(-1,-1),.3,colors.HexColor('#d3dce2')),
   ('LEFTPADDING',(0,0),(-1,-1),7),('RIGHTPADDING',(0,0),(-1,-1),7),('TOPPADDING',(0,0),(-1,-1),7),('BOTTOMPADDING',(0,0),(-1,-1),7)]))
  _,h=t.wrap(CW,800);assert y-h>=M,('table below page',page,y,h)
  t.drawOn(c,M,y-h);return y-h-12
 def picture(name,y,width=CW,marks=()):
  path=R/(name+'_640x480.png')
  if a.draft and not path.exists():
   early=ROOT/'build/map_v018'/(name+'.png')
   path=early if early.exists() else R/'fixture_map_b_640x480.png'
  used.append(path)
  h=width*.75;x=M+(CW-width)/2;assert y-h>=M
  c.drawImage(str(path),x,y-h,width,h,mask='auto')
  for number,px,py in marks:
   xx=x+px/640*width;yy=y-py/480*h
   c.setFillColor(colors.white);c.setStrokeColor(colors.HexColor('#00899a'));c.setLineWidth(1.2);c.circle(xx,yy,7,fill=1,stroke=1)
   c.setFillColor(colors.black);c.setFont('ManualCN',9);c.drawCentredString(xx,yy-3,str(number))
  return y-h-8

 y=start('异星沙盒 新手说明书')
 y=p('先分清三个地点，再开始采矿。通关：把8份燃料存入BANK，警报响起后，在90秒内到右下飞船按E。建议先读本页和第2页，再开始操作。游玩中查阅说明书前，先按P暂停。',y)
 y=picture('fixture_map_b',y,marks=[(1,76,92),(2,320,226),(3,550,402)])
 y=p('上图为B地图初态。圆圈数字是说明书标记。A地图的三个补给／撤离地点相同。',y,9)
 y=table([['标记与位置','在这里做什么'],['1  左上基地 BASE E','站在建筑下方平台，按E存入随身C，并补满生命、氧气和工具能量。'],['2  中部营地 CAMP E','BANK达到2后可用。站稳按E激活，之后可在这里存入、补给；死亡重试也可从这里继续。'],['3  右下飞船 SHIP E','撤离终点。BANK达到8后，在飞船旁按E完成任务。这里不接收背包燃料，也不补氧。']],[122,CW-122],y)
 y=p('第一步只做一件事：挖基地右下的起步矿，背满4C，原路回左上基地按E。不要背着第一包燃料直接去飞船。',y)

 y=start('存入成功 要看到这些变化')
 y=p('示例：画面显示ORE 016、C 4/4、BANK 0/8、OXY 040%，角色在右下飞船。这表示挖到了16格矿，4份燃料仍在背包；应回左上基地存入。',y)
 y=picture('fixture_ship_cargo',y,width=385)
 y=p('图为固定状态的交互示例。飞船提示SHIP: BANK8 ONLY，并用GO BASE/CAMP E指引玩家回补给点。',y,9)
 y=table([['观察项','去错飞船时','回基地按E后'],['随身燃料 C','4/4','0/4'],['已存燃料 BANK','0/8','4/8'],['累计矿石 ORE','016','仍是016'],['氧气／能量／生命','40／92／91','100／100／100']],[150,170,CW-320],y)
 y=p('补给步骤：松开移动键 → 落在BASE E或已解锁的CAMP E平台上 → 点按E → 检查C减少、BANK增加、三项资源回满。空背包也能按E补给。',y)
 y=p('补满后一秒内氧气保持100，之后正常耗氧。补给不会重置已经开始的90秒撤离计时。悬空按E、营地未解锁或站错地点都会有提示。',y)

 y=start('按键和工具 随用随查')
 y=table([['按键','作用'],['A / D','左右移动；F前向瞄准随角色朝向改变。'],['W / 空格','跳跃；靠近梯子时向上攀爬。'],['J','每次按下只使用一段工具，需松开后再次点按。'],['F / I / K','前方／上方／下方瞄准。先看光标，再按J。'],['E / Enter','标题开始；基地／营地存入与补给；飞船撤离。'],['P / M / L','P暂停及继续；M板卡音效静音；L只在新任务标题切地图。'],['R','失败页按一次保留进度重试，再Enter继续；游玩中双击R清空任务；胜利页按R开新局。']],[110,CW-110],y)
 y=table([['数字键与工具','有效一笔的PWR','使用场景'],['1 钻头','1','采蓝矿、挖岩；3血爬虫每笔伤1。'],['2 沙','2','填充或支护；沙会沉降。'],['3 水','8','向岩浆浇水，冷却成可站立的岩石。'],['4 火','4','点燃粘结燃料闸；等火熄灭再通过。'],['5 岩石','4','搭台阶、支柱或封堵。'],['6 岩浆','8','BANK4解锁；封路、烧死爬虫，也会伤玩家。']],[110,125,CW-235],y)
 y=p('光标就是本次3×4格操作范围。角色比笔刷宽；向下挖井时，需要左右挪一点、重叠挖开，才能落下。满4C时停止采蓝矿，先去存入。',y)

 y=start('B地图 推荐通关路线')
 y=picture('fixture_map_b',y,marks=[(1,176,140),(2,76,92),(3,320,226),(4,64,288),(5,496,216),(6,577,356),(7,550,408),(8,236,310),(9,196,200)])
 y=p('1 → 2：选1钻头，F前挖、K下挖，采完起步16格蓝矿。C4/4时回左上基地E，得到BANK4；再到3营地按E。',y)
 y=p('3 → 4 → 3：从营地向左下长梯，到熔沟右岸。PWR先补满100；面朝左，3水＋F前向，点按J逐段冷却，形成石桥后再前进。换1钻头采8格矿，回营地E，BANK变6。',y)
 y=p('3 → 5 → 3：向右上进入沙室，从侧面钻入、跳过立柱，采完8格青蓝矿。避免直接挖头顶沙梁；可用5岩石支护。回营地E，BANK变8，开始90秒撤离。',y)
 y=p('3 → 5 → 6 → 7：向右上走到最右竖井，下到水池底。用1钻头＋K，左右重叠挖开池底两层岩石，落到底部后向左去飞船，按E。',y)
 y=p('第一包走错飞船的回程：7沿最底层向左到8长梯，W爬到中层，向左接9短梯；爬到顶部后W+A跳回2基地，站稳按E。可先按P暂停看清路线。',y)
 y=p('熟悉后可换中央火闸路线：钻开中部甲板，下降至燃料闸，4火＋K点燃，退开等火熄灭，再沿中央竖井下到最底层并向右去飞船。',y,9.8)

 y=start('A地图 起步相同 深矿换方向')
 y=picture('fixture_map_a',y,marks=[(1,176,140),(2,76,92),(3,320,226),(4,604,292),(5,288,340),(6,478,365),(7,550,408)])
 y=p('1 → 2 → 3：采完起步16格矿，回左上基地E存4C，再到中部营地E激活。不要去右下飞船交第一包货。',y)
 y=p('3 → 4 → 3：从营地向右，经梯井和水道入口到熔沟左岸。先补满PWR；3水＋K向下冷却，逐段向右铺桥。到沟后换1钻头＋F采完8格矿，再回营地存到BANK6。',y)
 y=p('3 → 5 → 3：从营地下到左下沙室，从侧面挖入，采完沙梁下的8格矿。回营地E存到BANK8，警报开始。',y)
 y=p('3 → 6 → 7：向右走回廊，沿原右侧梯井下行，必要时用1钻头＋K打开入口落脚石。到右下飞船站稳按E。',y)
 y=p('两图都有32格蓝矿：16格起步矿产4C，两处深矿各8格、各产2C。沙堆和背景里的亮点不都属于可采蓝矿，观察ORE和C的实际变化。',y)
 y=p('物理：沙会沉降成坡，挖掉支撑会坍落；水按重力、压差和有限惯性流动，平衡后稳定。少量天然岩格视为可挖的背墙连接点，是离散支撑抽象；普通岩石靠邻块传递承托，工具石和水冷石没有永久锚点，断支撑或悬空会下落。岩浆有黏性，流动比水慢；水冷可成桥，但桥仍需要支撑。',y,9.3)
 y=p('小怪：BANK4后出现两只红色爬虫，会巡逻、追击并受真实地形碰撞和重力约束。接触伤5，带短暂受伤冷却；钻头每笔伤1，爬虫3血；火会持续伤害，岩浆直接烧死，水中行走减慢。BASE和已解锁CAMP是安全区；暂停及胜负终局冻结小怪。击杀记入KILLS，每只成绩+50。',y,9.3)

 y=start('卡住时 按现象处理')
 y=table([['看到的现象','怎么做'],['挖了16矿，却提示不能离开','看BANK。如果还是0、C是4，先去左上基地E。ORE是累计矿数，不能直接替代BANK。'],['第一包已背到右下飞船','B图可沿最底层向左到长梯，上爬接左上短梯，W+A回基地平台。第4页标出回程8、9号梯子；不需要清档。'],['按E氧气没有变化','先看地点。飞船不补给；基地要落在平台上，营地要求BANK≥2。成功会显示HP O2 PWR FULL，OXY/PWR/YOU同时到100。'],['J按着不继续挖','松开J再点按。每次只执行一段；确认当前是1钻头、瞄准方向正确。'],['向下挖开了，角色却下不去','井比身体窄。保持K向下，左右小幅移动，再补几笔重叠钻击。'],['背包满了，矿还在','C上限4。回补给点E存入；满包时不会继续采蓝矿。'],['氧气低／工具能量不足','及时回BASE E或CAMP E补给。需要思考路线时按P暂停，暂停会冻结氧耗与撤离计时。'],['死亡后怎样继续','失败页按R，再Enter。BANK和地形保留，随身C放入安全救援罐；靠近罐子自动回收，再去存入。'],['键盘没有反应','点击电脑控制器窗口，确认选对COM且已连接。USB掉线先松键、稳固线缆，再手动重连；游戏画面在VGA显示器。']],[140,CW-140],y)
 y=p('撤离前准备：最后一包交入前先想好回程；BANK8后看90秒倒计时，补给可以恢复资源，但不能让时间重新开始。目标是到右下飞船按E。',y)
 y=p('头顶血条与底栏YOU是角色生命。C是随身燃料，BANK是安全进度；最佳成绩仅保留到板卡复位或断电。说明书与游戏均以v0.19为准。',y,9.8)
 assert page==6;c.save()
 meta={'version':version,'draft':a.draft,'pages':page,'pdf_path':target.relative_to(ROOT).as_posix(),'pdf_sha256':sha(target),'source_sha256':{'tools/make_player_manual.py':sha(Path(__file__))},'figure_sha256':{p.relative_to(ROOT).as_posix():sha(p) for p in set(used)},'layout_bounds_checked':True,'hardware_opened':False}
 out=ROOT/'build/manual_v019';out.mkdir(parents=True,exist_ok=True);(out/('draft_metadata.json' if a.draft else 'metadata.json')).write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('PLAYER_MANUAL_CREATED',target,flush=True)

if __name__=='__main__':main()
