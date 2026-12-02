#include "Vas_play_top.h"
#include "verilated.h"
#include <iostream>
#include <sstream>
#include <fstream>
#include <string>
#include <memory>
#include <stdexcept>
#include <iomanip>

static std::unique_ptr<Vas_play_top> m;
static uint64_t clocks=0,actions=0;
static void cycle(){m->clk=0;m->eval();m->clk=1;m->eval();++clocks;}
static unsigned field(unsigned start,unsigned width){
 unsigned result=0;for(unsigned b=0;b<width;++b)result|=((m->stats[(start+b)/32]>>((start+b)%32))&1u)<<b;return result;
}
static void wait_world(){unsigned n=0;while(m->world_busy){cycle();if(++n>141670)throw std::runtime_error("world cycle budget");}}
static void command(unsigned c){m->command=c;m->command_valid=1;cycle();m->command_valid=0;cycle();if(m->world_busy)wait_world();}
static void frame(const std::string& keys){
 for(unsigned char c:keys)command(c);
 m->tick=1;cycle();m->tick=0;cycle();unsigned n=0;
 while(m->game_busy){cycle();if(++n>1600)throw std::runtime_error("game action budget");}
 ++actions;
 if(m->mode==1){m->world_step=1;cycle();m->world_step=0;wait_world();}
 if(m->px>312||m->py>194||m->oxygen>100||m->energy>100||m->health>100||m->fuel>4||field(4,4)>8)throw std::runtime_error("state range");
}
static void status(){
 std::cout<<"{\"px\":"<<m->px<<",\"py\":"<<unsigned(m->py)<<",\"facing\":"<<unsigned(m->facing)
 <<",\"mode\":"<<unsigned(m->mode)<<",\"aim\":"<<unsigned(m->aim)<<",\"tool\":"<<unsigned(m->tool)
 <<",\"oxygen\":"<<unsigned(m->oxygen)<<",\"energy\":"<<unsigned(m->energy)<<",\"health\":"<<unsigned(m->health)
 <<",\"ore\":"<<unsigned(m->ore)<<",\"fuel\":"<<unsigned(m->fuel)<<",\"bank\":"<<field(4,4)
 <<",\"seconds\":"<<field(16,13)<<",\"deaths\":"<<field(8,8)<<",\"cause\":"<<field(29,3)
 <<",\"relay\":"<<field(53,1)<<",\"evac\":"<<field(64,1)<<",\"evac_seconds\":"<<field(65,7)
 <<",\"layout\":"<<field(72,1)<<",\"grounded\":"<<unsigned(m->grounded)<<",\"ticks\":"<<m->ticks
 <<",\"commits\":"<<m->commits<<",\"physics_cycles\":"<<m->physics_cycles
 <<",\"kills\":"<<field(151,3)<<",\"alive\":"<<field(154,2)<<",\"enemy_words\":["<<uint32_t(m->enemies)<<","<<uint32_t(m->enemies>>32)<<"]"
 <<",\"actions\":"<<actions<<",\"clocks\":"<<clocks<<",\"stats_words\":[";
 for(unsigned i=0;i<5;++i){if(i)std::cout<<",";std::cout<<m->stats[i];}
 std::cout<<"]}"<<std::endl;
}
int main(int argc,char** argv){
 Verilated::commandArgs(argc,argv);m.reset(new Vas_play_top);m->vblank=1;m->rst=1;for(int i=0;i<8;++i)cycle();m->rst=0;wait_world();status();
 std::string line;
 while(std::getline(std::cin,line))try{
  std::istringstream in(line);std::string op,arg;unsigned n=0;in>>op;
  if(op=="step"){in>>n>>arg;for(unsigned i=0;i<n;++i)frame(arg=="-"?"":arg);status();}
  else if(op=="key"){in>>arg;for(unsigned char c:arg)command(c);status();}
  else if(op=="map"){
   in>>arg;std::ofstream f(arg);for(unsigned i=0;i<16640;++i){m->display_addr=i;cycle();cycle();f<<std::hex<<std::setw(2)<<std::setfill('0')<<unsigned(m->display_q)<<"\n";}f.close();status();
  }else if(op=="status")status();else if(op=="quit")break;
  else throw std::runtime_error("unknown operation");
 }catch(const std::exception& e){std::cout<<"{\"error\":\""<<e.what()<<"\"}"<<std::endl;return 2;}
 m->final();return 0;
}
