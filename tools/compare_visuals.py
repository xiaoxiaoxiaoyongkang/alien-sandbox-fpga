"""Grouped visual review. Hardware/reference correctness remains zero tolerance."""
from pathlib import Path
import argparse,json,math
from PIL import Image,ImageChops,ImageStat

def compare(actual,expected,group='scene',mode='play',mae_limit=.04,ssim_limit=.96):
    a=Image.open(actual).convert('RGB');b=Image.open(expected).convert('RGB')
    if a.size!=b.size or a.size!=(640,480):raise ValueError('Expected two 640x480 images')
    if group=='ui':
        regions=[(0,0,640,32),(0,448,640,480)]
        if mode!='play':regions.append((48,64,592,432))
        changed=0;total=0
        for box in regions:
            d=ImageChops.difference(a.crop(box),b.crop(box));changed+=sum(pixel!=(0,0,0) for pixel in d.get_flattened_data());total+=d.width*d.height
        return {'group':'ui','passed':changed==0,'changed_pixels':changed,'pixels':total,'tolerance':0}
    a=a.crop((0,32,640,448)).resize((160,104),Image.Resampling.BOX)
    b=b.crop((0,32,640,448)).resize((160,104),Image.Resampling.BOX)
    diff=ImageStat.Stat(ImageChops.difference(a,b));mae=sum(diff.mean)/(3*255)
    aa=list(a.convert('L').get_flattened_data());bb=list(b.convert('L').get_flattened_data());n=len(aa)
    x=sum(aa)/n;y=sum(bb)/n
    vx=sum((v-x)**2 for v in aa)/n;vy=sum((v-y)**2 for v in bb)/n;cov=sum((v-x)*(w-y) for v,w in zip(aa,bb))/n
    ssim=((2*x*y+6.5025)*(2*cov+58.5225))/((x*x+y*y+6.5025)*(vx+vy+58.5225))
    return {'group':'scene','passed':mae<=mae_limit and ssim>=ssim_limit,'mean_absolute_error':mae,'global_luminance_ssim':ssim,
            'limits':{'mae':mae_limit,'ssim':ssim_limit},'scope':'Art review metric; not a replacement for RTL pixel/timing tests'}

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('actual',type=Path);ap.add_argument('expected',type=Path)
    ap.add_argument('--group',choices=['ui','scene'],default='scene');ap.add_argument('--mode',default='play');ap.add_argument('--report',type=Path)
    a=ap.parse_args();r=compare(a.actual,a.expected,a.group,a.mode)
    if a.report:a.report.write_text(json.dumps(r,indent=2),encoding='utf-8')
    print(json.dumps(r,indent=2));raise SystemExit(0 if r['passed'] else 1)
