`timescale 1ns/1ps
`include "as_config.vh"
// Reconstruct visible coordinates from OUTPUT HS/VS, not internal DE delays.
module tb_capture;
    reg clk=0;always #20 clk=~clk;
    reg rst=1,cv=0;reg [7:0] cmd=0;
    wire [11:0] rgb;wire hs,vs,de;wire [31:0] commits,cycles;
    as_core dut(clk,rst,cv,cmd,rgb,hs,vs,de,commits,cycles, );
    reg prev_hs=1,prev_vs=1,aligned=0,prev_front=0;
    integer hx=-1000,vy=-1000,hs_width=0,vs_width=0;
    integer frame_no=0,fd=0,pixels=0,native_pixels=0,blank_checks=0;
    localparam PHYSICS_BUDGET=`AS_MATERIAL_CYCLES*(`AS_WORLD_W/2+1)*(`AS_WORLD_H/2+1);
    reg restart_sent=0,captures_complete=0,saw_loading=0;
    integer mf,sf,i;
    function [7:0] world_cell;
        input integer address;
        integer bank,offset;
        begin
            bank=address/4096;offset=address%4096;
            if(dut.world.front)case(bank)
                0:world_cell=dut.world.bank1_storage.banks[0].mem[offset];
                1:world_cell=dut.world.bank1_storage.banks[1].mem[offset];
                2:world_cell=dut.world.bank1_storage.banks[2].mem[offset];
                3:world_cell=dut.world.bank1_storage.banks[3].mem[offset];
                4:world_cell=dut.world.bank1_storage.banks[4].mem[offset];
                default:world_cell=0;endcase
            else case(bank)
                0:world_cell=dut.world.bank0_storage.banks[0].mem[offset];
                1:world_cell=dut.world.bank0_storage.banks[1].mem[offset];
                2:world_cell=dut.world.bank0_storage.banks[2].mem[offset];
                3:world_cell=dut.world.bank0_storage.banks[3].mem[offset];
                4:world_cell=dut.world.bank0_storage.banks[4].mem[offset];
                default:world_cell=0;endcase
        end
    endfunction
    initial begin repeat(6)@(negedge clk);rst=0;end
    always @(negedge clk) begin
        cv=0;
        if(!rst) begin
            if(frame_no==3 && hx==100 && vy==100 && !restart_sent)begin
                cmd="r";cv=1;restart_sent=1;
            end
            if(frame_no==3 && hx==101 && vy==100)begin cmd="r";cv=1;end
            if(restart_sent && dut.timing.y<480 && !dut.world.initialized)
                $fatal(1,"restart overwrote active video");
            if(!hs)hs_width=hs_width+1;
            if(!prev_hs && hs)begin
                if(hs_width!=96)$fatal(1,"HS width %0d",hs_width);
                hs_width=0;hx=-48;
            end else hx=hx+1;
            if(!vs)vs_width=vs_width+1;
            if(!prev_vs && vs) begin
                if(vs_width!=1600)$fatal(1,"VS width %0d",vs_width);
                vs_width=0;vy=-33;aligned=1;
            end else if(aligned && hx==0) vy=vy+1;
            if(aligned && hx==0 && vy==0)begin
                frame_no=frame_no+1;pixels=0;
                case(frame_no)
                    1:fd=$fopen("build/reports/title.rgb12","w");
                    2:fd=$fopen("build/reports/play.rgb12","w");
                    3:fd=$fopen("build/reports/physics.rgb12","w");
                endcase
                if(!fd)$fatal(1,"cannot open capture");
                if(frame_no<=3)begin
                    case(frame_no)
                        1:begin mf=$fopen("build/reports/title_world.hex","w");sf=$fopen("build/reports/title_state.json","w");end
                        2:begin mf=$fopen("build/reports/play_world.hex","w");sf=$fopen("build/reports/play_state.json","w");end
                        3:begin mf=$fopen("build/reports/physics_world.hex","w");sf=$fopen("build/reports/physics_state.json","w");end
                    endcase
                    for(i=0;i<`AS_WORLD_N;i=i+1)$fwrite(mf,"%02x\n",world_cell(i));
                    $fclose(mf);
                    $fwrite(sf,"{\"px\":%0d,\"py\":%0d,\"facing\":%0d,\"mode\":%0d,\"aim\":%0d,\"ticks\":%0d,\"notice\":%0d,\"health\":%0d,\"hurt\":%0d,\"oxygen\":%0d,\"energy\":%0d,\"ore\":%0d,\"fuel\":%0d,\"tool\":%0d,\"pose\":%0d,\"ready\":%0d,\"run_stats\":%0d}\n",
                        dut.draw_px,dut.draw_py,dut.draw_facing,dut.draw_mode,dut.draw_aim,dut.draw_ticks,dut.draw_notice,dut.draw_hp,dut.renderer.hurt_flash,dut.draw_o2,dut.draw_energy,dut.draw_ore,dut.draw_fuel,dut.draw_tool,dut.draw_pose,dut.draw_ready,dut.draw_stats);
                    $fclose(sf);
                end

            end
            if(aligned && hx>=0 && hx<640 && vy>=0 && vy<480)begin
                if(de!==1'b1 || ^rgb===1'bx)$fatal(1,"invalid output visible coordinate %0d,%0d",hx,vy);
                if(frame_no>=1 && frame_no<=3)begin
                    $fwrite(fd,"%03x\n",rgb);pixels=pixels+1;
                    native_pixels=native_pixels+1;
                    if((vy==0 || vy==479) && rgb!==12'h001)$fatal(1,"native frame edge RGB mismatch");
                    if(hx==639 && vy==479)begin
                        if(pixels!=307200)$fatal(1,"capture pixels %0d",pixels);
                        $fclose(fd);fd=0;
                        if(frame_no==1)begin cmd=13;cv=1;end
                        if(frame_no==3)begin
                            if(commits<1 || cycles>PHYSICS_BUDGET)$fatal(1,"physics integration");
                            captures_complete=1;
                        end
                    end
                end
            end else if(aligned)begin
                if(de!==1'b0 || rgb!==0)$fatal(1,"nonblack blank / DE mismatch %0d,%0d",hx,vy);
                blank_checks=blank_checks+1;
            end
            if(dut.world.front!=prev_front && dut.timing.y<480)$fatal(1,"world bank changed in visible frame");
            if(captures_complete && !dut.world.initialized)saw_loading=1;
            if(saw_loading && dut.world.initialized && dut.cache_ready)begin
                if(dut.timing.y<480)$fatal(1,"restart did not fit in vertical blank");
                if(dut.restart_budget_exceeded || dut.restart_cycles>=36000)$fatal(1,"restart max-cycle guard");
                $display("RESTART_MAX cycles=%0d overrun=%0d",dut.restart_cycles,dut.restart_budget_exceeded);
                $display("CAPTURE_PASS frames=3 native_pixels=%0d blank=%0d restart_atomic physics_budget=%0d",native_pixels,blank_checks,PHYSICS_BUDGET);
                $finish;
            end
            prev_front=dut.world.front;prev_hs=hs;prev_vs=vs;
        end
    end
    initial begin #80000000;$fatal(1,"capture timeout");end
endmodule
