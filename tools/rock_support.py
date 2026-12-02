"""Prepare cohesive rock support in unused high nibbles, no runtime PC work.

ROCK 0xF1 marks a diggable attachment to the cave back wall. Other rock carries
strength 0..14; the runtime RTL propagates support and detached fragments fall.
Bedrock and crystal sockets are fixed. Natural anchors are chosen inside rock
where possible; player-painted and quenched rock can never create an anchor.
"""
import heapq
from PIL import Image

def structuralize(image):
 w,h=image.size;cells=[int(x)&15 for x in image.getdata()];anchors=set()
 def valid(x,y):return 0<=x<w and 0<=y<h
 def field():
  strength=[0]*(w*h);queue=[]
  def push(i,q):
   if q>strength[i]:strength[i]=q;heapq.heappush(queue,(-q,i))
  for i,v in enumerate(cells):
   if v==6 or i in anchors:push(i,14)
  while queue:
   neg,i=heapq.heappop(queue);q=-neg
   if strength[i]!=q:continue
   x,y=i%w,i//w
   for dx,dy,cost in [(0,-1,0),(-1,0,1),(1,0,1),(0,1,1)]:
    xx,yy=x+dx,y+dy
    if valid(xx,yy) and cells[yy*w+xx]==1 and q>cost:push(yy*w+xx,q-cost)
  return strength
 strengths=field()
 while True:
  missing=[i for i,v in enumerate(cells) if v==1 and strengths[i]==0]
  if not missing:break
  def interior(i):
   x,y=i%w,i//w
   count=sum(valid(x+dx,y+dy) and cells[(y+dy)*w+x+dx] in (1,6)
             for dy in [-1,0,1] for dx in [-1,0,1] if dx or dy)
   return count,y,-x
  anchors.add(max(missing,key=interior));strengths=field()
 out=[((15 if i in anchors else strengths[i])<<4)|1 if v==1 else v for i,v in enumerate(cells)]
 assert all(v&15==cells[i] for i,v in enumerate(out))
 result=Image.new('L',(w,h));result.putdata(out)
 return result,{'anchors':[[i//w,i%w] for i in sorted(anchors)],'rock_cells':cells.count(1),
                'supported_rock_cells':sum(v==1 and strengths[i]>0 for i,v in enumerate(cells)),
                'max_strength':14,'anchor_code':241,'player_rock_code':225}
