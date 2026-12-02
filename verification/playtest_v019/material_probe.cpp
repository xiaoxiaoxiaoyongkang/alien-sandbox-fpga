#include "Vas_material.h"
#include "verilated.h"
#include <vector>
#include <iostream>
#include <fstream>
int main(int argc,char**argv){Verilated::commandArgs(argc,argv);Vas_material m;
 const int W=32,H=24;std::vector<unsigned>a(W*H),b(W*H);int stable=0;
 auto at=[&](int y,int x){return y<0||y>=H||x<0||x>=W?6:a[y*W+x];};
 auto put=[&](int y,int x,unsigned v){if(y>=0&&y<H&&x>=0&&x<W)b[y*W+x]=v;};
 for(int i=0;i<W*H;i++)a[i]=(i/W==22||i%W==0||i%W==16||i%W==31)?6:0;
 for(int y=4;y<14;y++)for(int x=4;x<8;x++){a[y*W+x]=4;a[y*W+x+16]=5;}
 for(int n=0;n<2000;n++){
  for(int y=n%2?-1:0;y<H;y+=2)for(int x=n%2?-1:0;x<W;x+=2){
   m.ia=at(y,x);m.ib=at(y,x+1);m.ic=at(y+1,x);m.id=at(y+1,x+1);
   m.left_mid=at(y+1,x-1);m.right_mid=at(y+1,x+2);m.below_left=at(y+2,x);m.below_right=at(y+2,x+1);
   m.left_low=at(y+2,x-1);m.right_low=at(y+2,x+2);m.left_top=at(y,x-1);m.right_top=at(y,x+2);m.above_left=at(y-1,x);m.above_right=at(y-1,x+1);
   m.bias=(x*7+y*3+n)%5<2;m.lava_tick=n%8<2;m.eval();
   put(y,x,m.oa);put(y,x+1,m.ob);put(y+1,x,m.oc);put(y+1,x+1,m.od);
  }
  int moved=0,potential=0,w=0,l=0;
  for(int i=0;i<W*H;i++){moved+=(a[i]&15)!=(b[i]&15);if((b[i]&15)==4){w++;potential+=i/W;}if((b[i]&15)==5)l++;}
  if(w!=40||l!=40){std::cerr<<"MASS_FAIL";return 2;}if(n>=100&&n<112){std::cout<<"STEP "<<n<<" changes";for(int i=0;i<W*H;i++)if((a[i]&15)!=(b[i]&15))std::cout<<" ("<<i%W<<","<<i/W<<":"<<std::hex<<a[i]<<"->"<<b[i]<<std::dec<<")";std::cout<<"\n";}
  a=b;stable=moved?0:stable+1;
  if(n%100==99)std::cout<<n+1<<" moved="<<moved<<" potential="<<potential<<" stable="<<stable<<"\n";
 }
 for(int y=18;y<22;y++){for(int x=0;x<W;x++)std::cout<<std::hex<<a[y*W+x]<<" ";std::cout<<std::dec<<"\n";}
 for(int y=0;y<H;y++){for(int x=0;x<W;x++)std::cout<<" R swL#"[at(y,x)&15];std::cout<<"\n";}
 std::cout<<"FINAL_STABLE "<<stable<<"\n";
 std::ofstream f("build/reports/idle_pool_cpp.hex");for(auto v:a)f<<std::hex<<v<<"\n";
}
