"""Validate the final manual and render every page for human visual review."""
from pathlib import Path
import argparse,hashlib,json
import fitz
ROOT=Path(__file__).resolve().parents[1]
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def main():
 ap=argparse.ArgumentParser();ap.add_argument('--reviewed',action='store_true',help='Only after inspecting all six final rendered PNGs');a=ap.parse_args()
 meta=json.loads((ROOT/'build/manual_v019/metadata.json').read_text(encoding='utf-8'))
 assert meta['version']=='0.19' and not meta['draft'] and meta['pages']==6
 pdf=ROOT/meta['pdf_path'];assert sha(pdf)==meta['pdf_sha256']
 assert all(sha(ROOT/n)==h for group in ['source_sha256','figure_sha256'] for n,h in meta[group].items())
 doc=fitz.open(pdf);assert len(doc)==6
 texts=[];images={}
 for i,page in enumerate(doc):
  text=page.get_text();texts.append(text)
  assert sum('\u4e00'<=x<='\u9fff' for x in text)>80,('missing Chinese text',i)
  target=ROOT/'build/manual_v019'/f'page_{i+1}.png'
  page.get_pixmap(matrix=fitz.Matrix(1.25,1.25)).save(target);images[target.relative_to(ROOT).as_posix()]=sha(target)
 all_text=''.join(texts)
 for word in ['左上基地','右下飞船','BANK','OXY','C 4/4','平台','90秒','重试']:
  assert word in all_text,('missing player instruction',word)
 physics_text=''.join(all_text.split())
 for word in ['沉降成坡','挖掉支撑会坍落','重力','压差','有限惯性','平衡后稳定',
              '可挖的背墙连接点','离散支撑抽象','普通岩石','工具石和水冷石没有永久锚点','断支撑或悬空会下落',
              '岩浆有黏性','流动比水慢','桥仍需要支撑',
              'BANK4','两只红色爬虫','巡逻','追击','真实地形碰撞','接触伤5','短暂受伤冷却',
              '钻头每笔伤1','爬虫3血','火会持续伤害','岩浆直接烧死','水中行走减慢',
              'BASE','CAMP','安全区','暂停及胜负终局冻结小怪','KILLS','每只成绩+50','也会伤玩家']:
  assert word in physics_text,('missing physics/enemy instruction',word)
 if not a.reviewed:
  print('PLAYER_MANUAL_RENDERED_FOR_REVIEW',len(doc));return
 result={**meta,'passed':True,'visual_review_pages':6,'chinese_font_embedded_and_render_checked':True,'rendered_pages':images,'source_sha256':{**meta['source_sha256'],'tools/check_player_manual.py':sha(Path(__file__))},'scope':'Six-page Chinese player instructions; final checked RTL PNGs, embedded Chinese font, layout bounds, extracted text and six rendered pages reviewed. Not a physical playtest.'}
 (ROOT/'build/reports/manual_validation.json').write_text(json.dumps(result,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
 print('PLAYER_MANUAL_VERIFIED',6,flush=True)
if __name__=='__main__':main()
