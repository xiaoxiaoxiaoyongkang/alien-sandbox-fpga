#include "Vas_core.h"
#include "verilated.h"
#include <vector>
#include <fstream>
#include <iostream>
#include <filesystem>
#include <iomanip>
#include <sstream>
#include <utility>
// Whole production core. Only reset/keyboard inputs are driven; images come
// solely from its actual RGB/HS/VS/DE pins, including all pipeline registers.
int main(int argc,char** argv){
 Verilated::commandArgs(argc,argv);
 unsigned warm=argc>1?std::stoul(argv[1]):800,count=argc>2?std::stoul(argv[2]):16;
 bool level=argc>3&&std::stoul(argv[3]);std::string out=argc>4?argv[4]:"capture";
 std::vector<std::pair<unsigned,std::string>> commands;
 if(argc>5){std::ifstream f(argv[5]);unsigned at;std::string keys;while(f>>at>>keys)commands.emplace_back(at,keys);}
 unsigned cmd_at=0,key_at=0;std::string queued;
 std::filesystem::create_directories(out);Vas_core m;uint64_t cycles=0;
 m.clk=0;m.rst=1;m.command_valid=0;m.command=0;
 auto cycle=[&](){m.clk=0;m.eval();m.clk=1;m.eval();++cycles;};
 for(int i=0;i<8;++i)cycle();m.rst=0;
 bool previous_vs=true,armed=false;unsigned frame=0,shot=0,pulse=0;uint8_t next=0;
 std::vector<uint8_t> pixels;pixels.reserve(640*480*3);
 while(shot<count){
  if(!commands.empty() && frame>=2 && !pulse){
   if(key_at>=queued.size() && cmd_at<commands.size() && commands[cmd_at].first<=m.physics_commits){queued=commands[cmd_at++].second;key_at=0;}
   if(key_at<queued.size()){next=queued[key_at++];pulse=1;}
  }
  if(pulse){m.command_valid=1;m.command=next;--pulse;}else m.command_valid=0;
  cycle();if(!m.de&&m.rgb!=0){std::cerr<<"Non-black blanking\n";return 2;}
  if(!previous_vs&&m.vs){armed=true;pixels.clear();}
  previous_vs=m.vs;
  if(armed&&m.de){
   pixels.push_back(((m.rgb>>8)&15)*17);pixels.push_back(((m.rgb>>4)&15)*17);pixels.push_back((m.rgb&15)*17);
   if(pixels.size()==640*480*3){
    armed=false;
    if(frame==0&&level){next='l';pulse=1;}
    if(commands.empty() && (frame==1 || (frame>1&&frame%60==0))){next='e';pulse=1;}
    if(frame>=warm){
     std::ostringstream name;name<<out<<"/frame_"<<std::setw(3)<<std::setfill('0')<<shot<<".ppm";
     std::ofstream f(name.str(),std::ios::binary);f<<"P6\n640 480\n255\n";f.write(reinterpret_cast<char*>(pixels.data()),pixels.size());++shot;
     std::cout<<"CORE_FRAME "<<frame<<" commits="<<m.physics_commits<<" cycles="<<m.physics_cycles<<"\n"<<std::flush;
    }
    ++frame;
   }
  }
  if(cycles>uint64_t(warm+count+10)*420000){std::cerr<<"capture clock bound\n";return 3;}
 }
 m.final();std::cout<<"CORE_CAPTURE_PASS frames="<<shot<<" pixels="<<shot*307200ull<<" clocks="<<cycles<<"\n";
}
