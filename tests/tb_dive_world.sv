`timescale 1ns/1ps
`include "as_config.vh"
`include "as_level_layout.vh"
module tb_dive_world;
 reg clk=0;always #5 clk=~clk;reg rst=1,restart=0,vblank=0,step=0,we=0,level=0,evac=0;
 reg[6:0] line=103;reg[14:0] da=0,ha=0;reg[7:0] hd=0;
 wire[7:0] dq,hq;wire busy,initialized,front;wire[31:0] commits,cycles;
 as_world dut(clk,rst,restart,vblank,step,da,dq,ha,hq,we,hd,busy,initialized,front,commits,cycles,level,evac,line);
 reg[7:0] seed[0:16639];integer i,k,v,n,sand,initial_sand,fallen,checks=0;
 task read_at(input integer address);begin @(negedge clk);da=address;@(negedge clk);end endtask
 task put(input integer row,col,input[7:0] value);begin @(negedge clk);ha=row*160+col;hd=value;we=1;@(negedge clk);we=0;end endtask
 task advance;begin @(negedge clk);step=1;@(negedge clk);step=0;n=0;
  while(dut.state!=7)begin @(negedge clk);n=n+1;if(n>`AS_MATERIAL_MAX_CYCLES)$fatal(1,"dive world max cycle");end
  if(cycles!=137280 && cycles!=141669)$fatal(1,"new content changed cycle budget");
  vblank=1;@(negedge clk);vblank=0;repeat(2)@(negedge clk);
 end endtask
 task mass;begin sand=0;fallen=0;for(i=0;i<16640;i=i+1)begin read_at(i);if(dq[3:0]==3)begin sand=sand+1;if(v?(i/160>39 && i%160>=110 && i%160<140):(i/160>65 && i%160<100))fallen=fallen+1;end end
  if(sand!=initial_sand)$fatal(1,"new level sand conservation %0d",sand);
 end endtask
 initial begin
  repeat(4)@(negedge clk);rst=0;
  for(v=0;v<2;v=v+1)begin
   if(v)begin level=1;restart=1;@(negedge clk);restart=0;end
   wait(initialized);if(v)$readmemh("assets/level2.hex",seed);else $readmemh("assets/world.hex",seed);
   initial_sand=0;for(i=0;i<16640;i=i+1)begin read_at(i);if(dq!==seed[i])$fatal(1,"selected seed mismatch");if(dq[3:0]==3)initial_sand=initial_sand+1;end
   if(initial_sand!=436)$fatal(1,"arch/heap quantity");
   repeat(8)begin advance;mass;end
   if(fallen!=0)$fatal(1,"supported arch collapsed before mining");
   for(i=(v?`AS_B_BEAM_LEFT:`AS_A_BEAM_LEFT);i<=(v?`AS_B_BEAM_RIGHT:`AS_A_BEAM_RIGHT);i=i+1)put(v?`AS_B_BEAM_TOP:`AS_A_BEAM_TOP,i,0);
   repeat(32)begin advance;mass;end
   if(fallen<12)$fatal(1,"unsupported arch failed to collapse %0d",fallen);checks=checks+1;
   $display("DIVE_WORLD_PROGRESS layout=%0d support_and_mass_ok",v);
   put(v?77:72,v?98:120,8'hf7);repeat(v?40:24)advance;
   for(i=(v?96:119);i<=(v?99:122);i=i+1)begin read_at((v?77:72)*160+i);if(dq[3:0]!=0)$fatal(1,"four-cell fuel gate did not burn through");end
   for(i=(v?78:73);i<=(v?81:76);i=i+1)begin read_at(i*160+(v?96:119));if(dq[3:0]!=0)$fatal(1,"fire failed to spread along retreat fuse");end
   checks=checks+1;
  end
  // Flood vents respect real rocks, including player-built barriers.
  put(96,156,6);put(95,156,8'he1);put(95,157,0);line=93;evac=1;advance;
  read_at(95*160+156);if(dq[3:0]!=1)$fatal(1,"evac source erased barrier");
  read_at(95*160+157);if(dq[3:0]!=5)$fatal(1,"evac source is visual only");checks=checks+1;
  $display("DIVE_WORLD_PASS checks=%0d both_actual_roms conserved_updates=80 total_updates=145 sand=436 support_collapse fire_propagation physical_lava_vents rock_barrier cycles_bounded",checks);$finish;
 end
 initial begin #(10*(145*`AS_MATERIAL_MAX_CYCLES+84*`AS_WORLD_N*2+100000));$fatal(1,"dive world watchdog");end
endmodule
