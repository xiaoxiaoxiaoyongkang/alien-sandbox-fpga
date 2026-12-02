`timescale 1ns/1ps
// Actual routed as_world submodule, including the native ROM/read mux/counter.
// Drive clock/reset/layout and quiescent external inputs; observe INIT_W only.
// This probe does not cover the surrounding core, VGA, gameplay, or board.
module tb_seed_native;
 reg clk=0,rst=1;always #5 clk=~clk;
 reg [7:0] expected[0:16639];integer layout,i,n,checked=0;reg selected=0;
 // Ports follow this v019 routed as_world boundary. D is the actual
 // parent level_select_reg[2]; all other external controls stay quiescent.
 as_world dut(
  .\commits_reg[0]_0 ('0),
  .clk(clk),
  .display_addr('0),
  .b_valid('0),
  .\vremaining_reg[0] ('0),
  .rescue_bad_reg('0),
  .\ore_reg[0] ('0),
  .\edit_data_reg[5] ('0),
  .\edit_data_reg[5]_0 ('0),
  .Q('0),
  .valid('0),
  .core_reset(rst),
  .front_d('0),
  .game_busy('0),
  .priming_reg('0),
  .priming_reg_0('0),
  .out('0),
  .safe_restart('0),
  .run_stats('0),
  .\FSM_onehot_state_reg[2]_0 ('0),
  .\banks[0].mem_reg ('0),
  .\banks[0].mem_reg_0 ('0),
  .D(selected),
  .\banks[4].mem_reg ('0),
  .\banks[4].mem_reg_0 ('0),
  .\banks[4].mem_reg_1 ('0),
  .\banks[4].mem_reg_2 ('0),
  .host_addr('0),
  .\by_reg[0]_0 ('0),
  .\banks[0].mem_reg_i_294 ('0),
  .\banks[0].mem_reg_i_241 ('0),
  .\banks[0].mem_reg_1 ('0),
  .b_addr('0),
  .\banks[1].mem_reg ('0),
  .\banks[2].mem_reg ('0),
  .\banks[3].mem_reg ('0),
  .\banks[4].mem_reg_3 ('0));
 wire [4:0] we0,we1;wire[7:0] data0[0:4],data1[0:4];wire[11:0] addr0[0:4],addr1[0:4];
 assign we0[0]=dut.bank0_storage.\banks[0].mem_reg .ENARDEN && dut.bank0_storage.\banks[0].mem_reg .WEA[0];
 assign data0[0]=dut.bank0_storage.\banks[0].mem_reg .DIADI[7:0];
 assign addr0[0]=dut.bank0_storage.\banks[0].mem_reg .ADDRARDADDR >> 3;
 assign we0[1]=dut.bank0_storage.\banks[1].mem_reg .ENARDEN && dut.bank0_storage.\banks[1].mem_reg .WEA[0];
 assign data0[1]=dut.bank0_storage.\banks[1].mem_reg .DIADI[7:0];
 assign addr0[1]=dut.bank0_storage.\banks[1].mem_reg .ADDRARDADDR >> 3;
 assign we0[2]=dut.bank0_storage.\banks[2].mem_reg .ENARDEN && dut.bank0_storage.\banks[2].mem_reg .WEA[0];
 assign data0[2]=dut.bank0_storage.\banks[2].mem_reg .DIADI[7:0];
 assign addr0[2]=dut.bank0_storage.\banks[2].mem_reg .ADDRARDADDR >> 3;
 assign we0[3]=dut.bank0_storage.\banks[3].mem_reg .ENARDEN && dut.bank0_storage.\banks[3].mem_reg .WEA[0];
 assign data0[3]=dut.bank0_storage.\banks[3].mem_reg .DIADI[7:0];
 assign addr0[3]=dut.bank0_storage.\banks[3].mem_reg .ADDRARDADDR >> 3;
 assign we0[4]=dut.bank0_storage.\banks[4].mem_reg .ENARDEN && dut.bank0_storage.\banks[4].mem_reg .WEA[0];
 assign data0[4]=dut.bank0_storage.\banks[4].mem_reg .DIADI[7:0];
 // The 256-byte tail is placed at physical words 768..1023. Upper two
 // address bits and the low four unused bits are tied high on BOTH ports.
 // Compare the logical eight bits and independently check slice alignment.
 assign addr0[4]={4'd0,dut.bank0_storage.\banks[4].mem_reg .ADDRARDADDR[11:4]};
 assign we1[0]=dut.bank1_storage.\banks[0].mem_reg .ENARDEN && dut.bank1_storage.\banks[0].mem_reg .WEA[0];
 assign data1[0]=dut.bank1_storage.\banks[0].mem_reg .DIADI[7:0];
 assign addr1[0]=dut.bank1_storage.\banks[0].mem_reg .ADDRARDADDR >> 3;
 assign we1[1]=dut.bank1_storage.\banks[1].mem_reg .ENARDEN && dut.bank1_storage.\banks[1].mem_reg .WEA[0];
 assign data1[1]=dut.bank1_storage.\banks[1].mem_reg .DIADI[7:0];
 assign addr1[1]=dut.bank1_storage.\banks[1].mem_reg .ADDRARDADDR >> 3;
 assign we1[2]=dut.bank1_storage.\banks[2].mem_reg .ENARDEN && dut.bank1_storage.\banks[2].mem_reg .WEA[0];
 assign data1[2]=dut.bank1_storage.\banks[2].mem_reg .DIADI[7:0];
 assign addr1[2]=dut.bank1_storage.\banks[2].mem_reg .ADDRARDADDR >> 3;
 assign we1[3]=dut.bank1_storage.\banks[3].mem_reg .ENARDEN && dut.bank1_storage.\banks[3].mem_reg .WEA[0];
 assign data1[3]=dut.bank1_storage.\banks[3].mem_reg .DIADI[7:0];
 assign addr1[3]=dut.bank1_storage.\banks[3].mem_reg .ADDRARDADDR >> 3;
 assign we1[4]=dut.bank1_storage.\banks[4].mem_reg .ENARDEN && dut.bank1_storage.\banks[4].mem_reg .WEA[0];
 assign data1[4]=dut.bank1_storage.\banks[4].mem_reg .DIADI[7:0];
 assign addr1[4]={4'd0,dut.bank1_storage.\banks[4].mem_reg .ADDRARDADDR[11:4]};
 initial begin
  for(layout=0;layout<2;layout=layout+1)begin
   rst=1;selected=layout;
   if(layout==0)$readmemh("assets/world.hex",expected);
   else $readmemh("assets/level2.hex",expected);
   repeat(32)@(negedge clk);rst=0;n=0;i=0;
   while(i<16640)begin
    @(negedge clk);n=n+1;
    if(n>34000)$fatal(1,"native seed init cycle budget layout=%0d",layout);
    // Vivado's native one-hot INIT_W flop, not the RTL enum encoding.
    if(dut.p_1_in===1'b1)begin
     if(i>=16384 && (
        dut.bank0_storage.\banks[4].mem_reg .ADDRARDADDR[13:12]!==dut.bank0_storage.\banks[4].mem_reg .ADDRBWRADDR[13:12] ||
        dut.bank1_storage.\banks[4].mem_reg .ADDRARDADDR[13:12]!==dut.bank1_storage.\banks[4].mem_reg .ADDRBWRADDR[13:12] ||
        dut.bank0_storage.\banks[4].mem_reg .WRITE_WIDTH_A!=18 || dut.bank0_storage.\banks[4].mem_reg .READ_WIDTH_B!=18 ||
        dut.bank1_storage.\banks[4].mem_reg .WRITE_WIDTH_A!=18 || dut.bank1_storage.\banks[4].mem_reg .READ_WIDTH_B!=18))
      $fatal(1,"native tail physical read/write geometry differs");
     if(dut.init_addr_reg!==i[14:0])$fatal(1,"native seed address layout=%0d i=%0d got=%0d",layout,i,dut.init_addr_reg);
     if(dut.bank_wdata!==expected[i])$fatal(1,"native selected seed layout=%0d i=%0d got=%h expected=%h",layout,i,dut.bank_wdata,expected[i]);
     if(we0[i/4096]!==1'b1 || we1[i/4096]!==1'b1 ||
        data0[i/4096]!==expected[i] || data1[i/4096]!==expected[i] ||
        addr0[i/4096]!==i%4096 || addr1[i/4096]!==i%4096)
      $fatal(1,"native world buffer write layout=%0d i=%0d we=%b/%b addr=%0d/%0d data=%h/%h",layout,i,we0[i/4096],we1[i/4096],addr0[i/4096],addr1[i/4096],data0[i/4096],data1[i/4096]);
     checked=checked+1;i=i+1;
     if(i%4096==0)begin $display("SEED_NATIVE_PROGRESS layout=%0d cells=%0d",layout,i);$fflush();end
    end
   end
   @(negedge clk);if(!dut.initialized)$fatal(1,"native initialization did not complete");
   $display("SEED_NATIVE_LAYOUT_PASS layout=%0d cells=%0d cycles=%0d",layout,i,n);
  end
  if(checked!=33280)$fatal(1,"native seed sample coverage");
  $display("SEED_NATIVE_PASS cells=%0d both_routed_seed_paths shared_tail_bank",checked);$finish;
 end
 initial begin #1500000;$fatal(1,"native seed watchdog");end
endmodule
