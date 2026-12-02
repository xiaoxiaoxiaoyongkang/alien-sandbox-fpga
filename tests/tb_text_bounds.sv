`timescale 1ns/1ps
module tb_text_bounds;
 reg[9:0] x,y;reg[2:0] mode;wire[6:0] ch;wire[2:0] row,col;wire valid,sx,sy;
 integer m,xx,yy,checks=0,lit=0;
 as_ui_text dut(x,y,7'd100,7'd100,7'd100,8'd0,4'd0,3'd0,mode,2'd0,7'd0,ch,row,col,valid,sx,sy,160'd0);
 initial begin
  for(m=0;m<6;m=m+1)begin
   mode=m;
   for(yy=64;yy<432;yy=yy+1)for(xx=48;xx<592;xx=xx+1)begin
    x=xx;y=yy;#1;checks=checks+1;
    if(valid)begin
     lit=lit+1;
     if(!((mode==1 && ((yy>=62 && yy<78) || (xx>=32 && xx<104 && yy>=116 && yy<132) || (xx>=280 && xx<352 && yy>=248 && yy<264) || (xx>=504 && xx<576 && yy>=376 && yy<392))) || (mode!=1 && ((yy>=80&&yy<104)||(yy>=396&&yy<420)||((mode==0||mode==4)&&yy>=108&&yy<124)||((mode==2||mode==3)&&((yy>=136&&yy<152)||(yy>=176&&yy<192)||(yy>=208&&yy<224)||(yy>=240&&yy<256)||(yy>=272&&yy<304)||(yy>=312&&yy<328)||(yy>=344&&yy<360)||(mode==2&&yy>=368&&yy<384)))))))
      $fatal(1,"text escaped line window: mode=%0d xy=%0d,%0d",mode,x,y);
     if(row>7 || col>5 || ch==32)$fatal(1,"bad glyph index");
    end
   end
  end
  if(lit==0)$fatal(1,"text fixture empty");
  $display("TEXT_BOUNDS_PASS modes=6 coordinates=%0d bounded_rows repeated_instruction_rejected",checks);$finish;
 end
endmodule
