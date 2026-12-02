`default_nettype none
`include "as_ui_layout.vh"
(* use_dsp="no" *) module as_ui_text(
 input wire[9:0] x,y,input wire[6:0] oxygen,energy,health,
 input wire[7:0] ore,input wire[3:0] fuel,input wire[2:0] tool,mode,
 input wire[1:0] aim,input wire[6:0] notice,
 output wire[6:0] ch,output wire[2:0] row,col,
 output wire valid,sub_x,sub_y,input wire[159:0] run_stats
);
 reg[127:0] message;reg[9:0] left,top;reg[4:0] columns;reg large_text;
 wire[2:0] cause=run_stats[31:29];wire[12:0] seconds=run_stats[28:16];
 wire[7:0] deaths=run_stats[15:8];wire[3:0] saved=run_stats[7:4];
 wire[3:0] notice_kind=run_stats[57:54];wire[2:0] deposited=run_stats[60:58],lost=run_stats[63:61];
 wire[6:0] evac_seconds=run_stats[71:65];wire evac_active=run_stats[64];
 wire[15:0] best=run_stats[88:73];
 wire[7:0] grade=(run_stats[115:114]==2)?8'h53:(run_stats[115:114]==1)?8'h41:8'h42;
 wire[17:0] gross=18'd1000+saved*18'd100+({10'd0,ore}<<1)+run_stats[153:151]*18'd50;
 wire[17:0] penalty={5'd0,seconds}+deaths*18'd100;
 wire[13:0] score=(gross>penalty)?gross-penalty:14'd0;
 function[7:0] digit(input[17:0] n);begin digit=8'd48+n%10;end endfunction
 always @*begin
  message=0;left=0;top=0;columns=0;large_text=0;
  if(y>=`AS_UI_TOP_TEXT_Y && y<`AS_UI_TOP_TEXT_Y+16)begin
   top=`AS_UI_TOP_TEXT_Y;columns=10;
   if(x<168)begin left=32;message={"OXY ",digit(oxygen/100),digit(oxygen/10),digit(oxygen),"%        "};end
   else if(x<328)begin left=192;message={"PWR ",digit(energy/100),digit(energy/10),digit(energy),"%        "};end
   else if(x<488)begin left=352;message={"ORE ",digit(ore/100),digit(ore/10),digit(ore),"         "};end
   else begin left=512;message={"BANK ",digit(saved),"/8        "};end
  end else if(mode==1 && y>=62 && y<78)begin
   left=224;top=62;columns=16;
   if(evac_active)message={"EVAC ",digit(evac_seconds/100),digit(evac_seconds/10),digit(evac_seconds),"S SHIP E"};
   else if(notice!=0 && notice_kind==9)message="GO BASE/CAMP E  ";
   else if(notice!=0 && (notice_kind==2 || notice_kind==3 || notice_kind==4 || notice_kind==6 || notice_kind==11))message="HP O2 PWR FULL  ";
   else if(fuel!=0)message=(saved<4)?"GO BASE: E STORE":"GO CAMP: E STORE";
   else if(saved<4)message=run_stats[72]?"B DIVE1 STORE4  ":"A DIVE1 STORE4  ";
   else message=run_stats[72]?"B LEFT THEN UP  ":"A DEEP ORE X2   ";
   if(x>=472 && saved>=4)begin left=480;columns=12;message={"KILLS",digit(run_stats[153:151])," BUGS",digit({17'd0,run_stats[154]}+{17'd0,run_stats[155]}),"    "};end
  end else if((mode==0 || mode==4) && y>=108 && y<124)begin
   left=224;top=108;columns=16;message={"L MAP ",(run_stats[72]?8'h42:8'h41)," BEST",digit(best/1000),digit(best/100),digit(best/10),digit(best)};
  end else if(mode==1 && (notice!=0 || |run_stats[1:0]) && y>=38 && y<54)begin
   left=224;top=38;columns=16;
   if(run_stats[1])message="FRAME BUDGET ERR";
   else if(run_stats[0])message="R AGAIN TO RESET";
   else case(notice_kind)
    1:message="CARGO FULL: E   ";
    2:message={"STORED +",digit(deposited)," B",digit(saved),"/8  "};
    3:message="RELAY ONLINE    ";4:message="LAVA STOPS BUGS ";5:message="EVAC 90S SHIP E ";
    6:message="CAMP SAVED      ";7:message="CARGO RECOVERED ";8:message="STORE 4 FOR LAVA";
    9:message="SHIP: BANK8 ONLY";10:message="STORE 2 FOR CAMP";
    11:message="SUPPLIES FULL   ";12:message="LAND ON BASE PAD";
    13:message="BASE OR CAMP E  ";14:message="BUGS! DRILL/LAVA";15:message="BUG CLEARED +50 ";default:message="STORE 8 TO LEAVE";
   endcase
  end else if(mode==1 && run_stats[2] && y>=38 && y<54)begin
   left=8;top=38;columns=12;message="M SOUND OFF     ";
  end else if(mode!=2 && mode!=3 && y>=`AS_UI_BOTTOM_TEXT_Y && y<`AS_UI_BOTTOM_TEXT_Y+16 && x>=228 && x<624)begin
   top=`AS_UI_BOTTOM_TEXT_Y;
   if(x<324)begin
    left=228;columns=8;
    case(tool)0:message="1 DRILL         ";1:message="2 SAND          ";2:message="3 WATER         ";3:message="4 FIRE          ";4:message="5 ROCK          ";default:message="6 LAVA          ";endcase
   end else if(x<420)begin left=324;columns=8;message={"YOU ",digit(health/100),digit(health/10),digit(health),"         "};end
   else if(x<564)begin
    left=420;columns=12;
    case(aim)1:message="AIM UP I        ";2:message="AIM DOWN K      ";default:message="AIM FRONT F     ";endcase
   end else begin left=576;columns=4;message={"C",digit(fuel),"/4            "};end
  end else if(mode==1 && y>=116 && y<132 && x>=32 && x<104)begin
   left=32;top=116;columns=6;message="BASE E          ";
  end else if(mode==1 && y>=248 && y<264 && x>=280 && x<352)begin
   left=280;top=248;columns=6;message="CAMP E          ";
  end else if(mode==1 && y>=376 && y<392 && x>=504 && x<576)begin
   left=504;top=376;columns=6;message="SHIP E          ";
  end else if(mode!=1)begin
   if(y>=`AS_UI_PANEL_HEADER_Y && y<`AS_UI_PANEL_HEADER_Y+24)begin
    top=`AS_UI_PANEL_HEADER_Y;large_text=1;
    case(mode)
     0:begin message=run_stats[72]?"B SUNKEN RIFT   ":"A TERRACED CAVE ";columns=run_stats[72]?13:15;end
     2:begin message="ESCAPE COMPLETE ";columns=15;end
     3:begin message="MISSION FAILED  ";columns=14;end
     4:begin message="PAUSED          ";columns=6;end
     default:begin message="LOADING         ";columns=7;end
    endcase
    left=(640-columns*18)/2;
   end else if(mode!=5 && y>=`AS_UI_PANEL_ACTION_Y && y<`AS_UI_PANEL_ACTION_Y+24)begin
    top=`AS_UI_PANEL_ACTION_Y;large_text=1;
    if(mode==0)begin message="ENTER TO START  ";columns=14;end
    else if(mode==4)begin message="P TO CONTINUE   ";columns=13;end
    else if(mode==3)begin message="R TO RETRY      ";columns=10;end
    else begin message="R NEW MISSION   ";columns=13;end
    left=(640-columns*18)/2;
   end else if(mode==2 || mode==3)begin
    columns=16;left=224;
    if(y>=136 && y<152)begin
     top=136;
     if(mode==2)message="MISSION SUCCESS ";
     else case(cause)1:message="KILLED BY LAVA  ";2:message="KILLED BY FIRE  ";3:message="OUT OF OXYGEN   ";5:message="EVAC TIMEOUT    ";4:message="DROWNED         ";6:message="CRAWLER ATTACK  ";default:message="MISSION ENDED   ";endcase
    end else if(y>=176 && y<192)begin top=176;message={"TIME ",digit(seconds/1000),digit(seconds/100),digit(seconds/10),digit(seconds),"S      "};end
    else if(y>=208 && y<224)begin top=208;message={"DEATHS ",digit(deaths/100),digit(deaths/10),digit(deaths),"      "};end
    else if(y>=240 && y<256)begin top=240;message={"ORE ",digit(ore/100),digit(ore/10),digit(ore),"         "};end
    else if(y>=272 && y<288)begin top=272;message={"BANK ",digit(saved),"/8        "};end
    else if(y>=288 && y<304)begin top=288;message={"KILLS ",digit(run_stats[153:151])," +50 EACH"};end
    else if(y>=312 && y<328)begin top=312;message={"SCORE ",digit(score/1000),digit(score/100),digit(score/10),digit(score)," R ",grade,"  "};end
    else if(y>=344 && y<360 && mode==3)begin top=344;
     if(run_stats[150])message={"BASE LOCKER ",digit(run_stats[52:49]),"   "};
     else message={"DROP ",digit(lost)," SAVED ",digit(saved),"  "};end
    else if(y>=344 && y<360 && mode==2)begin top=344;message={"BEST ",digit(best/1000),digit(best/100),digit(best/10),digit(best),"       "};end
    else if(y>=368 && y<384 && mode==2)begin top=368;message={"BADGES ",(run_stats[111]?8'h54:8'h2d)," ",(run_stats[112]?8'h44:8'h2d)," ",(run_stats[113]?8'h38:8'h2d),"    "};end
    else columns=0;
   end
  end
 end
 as_text_layout span(x,y,left,top,columns,large_text,message,ch,row,col,valid,sub_x,sub_y);
endmodule
`default_nettype wire
