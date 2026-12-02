`default_nettype none
// Alternating 2x2 Margolus blocks. Every output has exactly one owner.
module as_material(
    input wire [7:0] ia, ib, ic, id,
    input wire bias,
    output reg [7:0] oa, ob, oc, od,
    input wire [7:0] left_mid,right_mid,below_left,below_right,left_low,right_low,
    input wire [7:0] left_top,right_top,above_left,above_right,
    input wire lava_tick
);
    localparam AIR=0, ROCK=1, SAND=3, WATER=4, LAVA=5, FIRE=7, FUEL=8;
    reg [7:0] a,b,c,d,t,sa,sb,sc,sd;
    reg [3:0] moved;
    // Sand uses existing high bits: speed[7:6], fractional fall credit[5:4].
    // On a supported surface credit records roll direction (1 right, 2 left).
    function [7:0] accelerate;
        input [7:0] v;reg [3:0] sum;reg [1:0] speed;
        begin
            speed=v[7:6]==3?2'd3:v[7:6]+2'd1;
            sum={2'd0,v[5:4]}+{2'd0,v[7:6]}+4'd1;
            accelerate={speed,sum[1:0],4'd3};
        end
    endfunction
    function fall_now;
        input [7:0] v;reg [3:0] sum;
        begin sum={2'd0,v[5:4]}+{2'd0,v[7:6]}+4'd1;fall_now=(sum>=4);end
    endfunction
    function [7:0] downhill;
        input [7:0] v;input rightward;
        begin downhill={2'd2,(rightward?2'd1:2'd2),4'd3};end
    endfunction
    function [7:0] rolling;
        input [7:0] v;input rightward;reg[1:0] speed;
        begin speed=(v[7:6]==0)?2'd2:v[7:6]-2'd1;rolling={speed,(rightward?2'd1:2'd2),4'd3};end
    endfunction
    function roll_allowed;
        input[7:0] v,support,landing,outer;input rightward;
        begin
            // Static friction yields on two consecutive downhill cell steps.
            // Moving grains retain a bounded roll, losing one speed level/step.
            roll_allowed=v[3:0]==3 && support[3:0]==3 && landing[3:0]==3 &&
                (outer[3:0]==0 || (v[7:6]!=0 && v[5:4]==(rightward?2'd1:2'd2)));
        end
    endfunction
    function [7:0] rest;
        input [7:0] v;
        begin
            if(v[3:0]==3)rest=(v[7:6]==0)?8'd3:{(v[7:6]-2'd1),v[5:4],4'd3};
            else rest=v;
        end
    endfunction
    function [7:0] age;
        input [7:0] v;
        begin
            if (v[3:0]==FIRE) age=(v[7:4]>1) ? v-8'h10 : 8'h00;
            else age=v;
        end
    endfunction
    function mobile;
        input [7:0] v;
        begin mobile=(v[3:0]==SAND || v[3:0]==WATER || (v[3:0]==LAVA && lava_tick) || v[3:0]==FUEL || (v[3:0]==ROCK && v[7:4]==0)); end
    endfunction
    function fluid;
        input [7:0] v;
        begin fluid=(v[3:0]==WATER || (v[3:0]==LAVA && lava_tick) || v[3:0]==FUEL); end
    endfunction
    // Viscous lava rests between moves; cooling reactions ignore this delay.
    function [7:0] flow_state;
        input[7:0] v;input lateral;
        begin flow_state={4'he,v[3:0]};end
    endfunction
    // Rock high nibble: 15 is a diggable cave-wall anchor; 0..14 is
    // propagated support. Player-created/quench rock never becomes an anchor.
    function[3:0] strength(input[7:0] v);begin
        strength=(v[3:0]==6 || v[3:0]==2)?4'd14:
                 (v[3:0]==ROCK)?((v[7:4]==15)?4'd14:v[7:4]):4'd0;
    end endfunction
    function[3:0] weaker(input[3:0] v);begin weaker=(v==0)?0:v-1'b1;end endfunction
    function[7:0] supported(input[7:0] v,up,down,l,r);
        reg[3:0] q,z;
        begin
            if(v[3:0]!=ROCK || v[7:4]==15)supported=v;
            else begin
                q=(down[3:0]==SAND || down[3:0]==LAVA)?4'd14:strength(down);
                z=weaker(strength(up));if(z>q)q=z;
                z=weaker(strength(l));if(z>q)q=z;
                z=weaker(strength(r));if(z>q)q=z;
                supported={q,4'd1};
            end
        end
    endfunction
    // Finite pressure impulse. Columns feed it; horizontal transmission loses
    // one level. Lateral moves follow a pressure gradient, never random reversal.
    function[7:0] pressure(input[7:0] v,up,l,r);
        reg[3:0] q,z;
        begin
            pressure=v;
            if(v[3:0]==WATER || v[3:0]==LAVA || v[3:0]==FUEL)begin
                q=weaker(v[7:4]);
                if(up[3:0]==v[3:0])q=14;
                if(l[3:0]==v[3:0])begin z=weaker(l[7:4]);if(z>q)q=z;end
                if(r[3:0]==v[3:0])begin z=weaker(r[7:4]);if(z>q)q=z;end
                pressure={q,v[3:0]};
            end else if(v[3:0]==AIR && v[7:4]!=0)begin
                if(v[7:4]<=2)z=WATER;else if(v[7:4]<=4)z=LAVA;else z=FUEL;
                if(up[3:0]!=z && (v[4]?l[3:0]!=z:r[3:0]!=z))pressure=0;
            end
        end
    endfunction
    // A pressure-created vacancy requests replacement from upstream. This
    // carries a local pressure wave without allowing the next partition to
    // undo the transfer. AIR metadata has no mass and is consumed by gravity.
    function[7:0] vacancy(input[7:0] v,input rightward);reg[3:0] tag;begin
        tag=(v[3:0]==WATER)?1:(v[3:0]==LAVA)?3:5;
        vacancy={tag+(rightward?4'd0:4'd1),4'd0};
    end endfunction
    function vacancy_accept(input[7:0] space,v,input rightward);begin
        vacancy_accept=space[7:4]==0 || space==vacancy(v,rightward);
    end endfunction
    function lateral_ok(input[7:0] v,up,behind);begin
        lateral_ok=v[7:4]!=0 && (up[3:0]==v[3:0] ||
            (behind[3:0]==v[3:0] && behind[7:4]>v[7:4]));
    end endfunction
    function[7:0] lateral_state(input[7:0] v,input rightward);begin
        lateral_state={weaker(v[7:4]),v[3:0]};
    end endfunction
    function fall;
        input [7:0] top,bot;
        begin fall=mobile(top) && (bot[3:0]==AIR ||
            (top[3:0]==SAND && (bot[3:0]==WATER || bot[3:0]==FUEL)) ||
            (top[3:0]==ROCK && (bot[3:0]==WATER || bot[3:0]==FUEL)) ||
            (top[3:0]==WATER && bot[3:0]==FUEL)); end
    endfunction
    function open_side;
        input [7:0] v;
        begin open_side=(v[3:0]!=1 && v[3:0]!=2 && v[3:0]!=3 && v[3:0]!=6 && v[3:0]!=9);end
    endfunction
    function ignites;
        input[7:0] v,n1,n2;
        begin ignites=(v[3:0]==FUEL && (n1[3:0]==FIRE || n2[3:0]==FIRE || n1[3:0]==LAVA || n2[3:0]==LAVA)) ||
                      (v[3:0]==9 && (n1[3:0]==FIRE || n2[3:0]==FIRE));end
    endfunction
    always @* begin
        a=age(ia); b=age(ib); c=age(ic); d=age(id); t=0;moved=0;sa=0;sb=0;sc=0;sd=0;
        // Water quenches lava. Fuel ignites on contact with fire or lava.
        if ((a[3:0]==WATER && c[3:0]==LAVA)||(a[3:0]==LAVA && c[3:0]==WATER)) begin
            a=(a[3:0]==LAVA)?ROCK:AIR;c=(c[3:0]==LAVA)?ROCK:AIR;
        end
        if ((b[3:0]==WATER && d[3:0]==LAVA)||(b[3:0]==LAVA && d[3:0]==WATER)) begin
            b=(b[3:0]==LAVA)?ROCK:AIR;d=(d[3:0]==LAVA)?ROCK:AIR;
        end
        if ((a[3:0]==WATER && b[3:0]==LAVA)||(a[3:0]==LAVA && b[3:0]==WATER)) begin
            a=(a[3:0]==LAVA)?ROCK:AIR;b=(b[3:0]==LAVA)?ROCK:AIR;
        end
        if ((c[3:0]==WATER && d[3:0]==LAVA)||(c[3:0]==LAVA && d[3:0]==WATER)) begin
            c=(c[3:0]==LAVA)?ROCK:AIR;d=(d[3:0]==LAVA)?ROCK:AIR;
        end
        if (ignites(ia,ib,ic)) a=8'hf7;
        if (ignites(ib,ia,id)) b=8'hf7;
        if (ignites(ic,ia,id)) c=8'hf7;
        if (ignites(id,ib,ic)) d=8'hf7;
        sa=supported(a,above_left,c,left_top,b);
        sb=supported(b,above_right,d,a,right_top);
        sc=supported(c,a,below_left,left_mid,d);
        sd=supported(d,b,below_right,c,right_mid);
        a=pressure(sa,above_left,left_top,sb);b=pressure(sb,above_right,sa,right_top);
        c=pressure(sc,sa,left_mid,sd);d=pressure(sd,sb,sc,right_mid);
        if (fall(a,c)) begin
            if(a[3:0]!=SAND || fall_now(a))begin t=c;c=a[3:0]==SAND?accelerate(a):(a[3:0]==ROCK)?a:flow_state(a,1'b0);a=t;moved[0]=1;moved[2]=1;end
            else a=accelerate(a);
        end
        if (fall(b,d)) begin
            if(b[3:0]!=SAND || fall_now(b))begin t=d;d=b[3:0]==SAND?accelerate(b):(b[3:0]==ROCK)?b:flow_state(b,1'b0);b=t;moved[1]=1;moved[3]=1;end
            else b=accelerate(b);
        end
        // Exactly one displacement per grain per update, no sealed-corner cut.
        if (bias) begin
            if (!moved[0] && mobile(a) && a[3:0]!=ROCK && !fall(a,c) && !moved[3] && d[3:0]==AIR && (open_side(ib)||open_side(ic))) begin t=d;d=a[3:0]==SAND?downhill(a,1'b1):flow_state(a,1'b0);a=t;moved[0]=1;moved[3]=1;end
            if (!moved[1] && mobile(b) && b[3:0]!=ROCK && !fall(b,d) && !moved[2] && c[3:0]==AIR && (open_side(ia)||open_side(id))) begin t=c;c=b[3:0]==SAND?downhill(b,1'b0):flow_state(b,1'b0);b=t;moved[1]=1;moved[2]=1;end
        end else begin
            if (!moved[1] && mobile(b) && b[3:0]!=ROCK && !fall(b,d) && !moved[2] && c[3:0]==AIR && (open_side(ia)||open_side(id))) begin t=c;c=b[3:0]==SAND?downhill(b,1'b0):flow_state(b,1'b0);b=t;moved[1]=1;moved[2]=1;end
            if (!moved[0] && mobile(a) && a[3:0]!=ROCK && !fall(a,c) && !moved[3] && d[3:0]==AIR && (open_side(ib)||open_side(ic))) begin t=d;d=a[3:0]==SAND?downhill(a,1'b1):flow_state(a,1'b0);a=t;moved[0]=1;moved[3]=1;end
        end
        if(!moved[0] && !moved[1])begin
            if(b[3:0]==AIR && roll_allowed(a,c,d,right_mid,1'b1))begin b=rolling(a,1'b1);a=0;moved[1]=1;end
            else if(a[3:0]==AIR && roll_allowed(b,d,c,left_mid,1'b0))begin a=rolling(b,1'b0);b=0;moved[0]=1;end
        end
        if(!moved[2] && !moved[3])begin
            if(d[3:0]==AIR && roll_allowed(c,below_left,below_right,right_low,1'b1))begin d=rolling(c,1'b1);c=0;moved[3]=1;end
            else if(c[3:0]==AIR && roll_allowed(d,below_right,below_left,left_low,1'b0))begin c=rolling(d,1'b0);d=0;moved[2]=1;end
        end
        if (bias) begin
            if (!moved[0] && !moved[1] && fluid(a) && b[3:0]==AIR && !fall(a,c) && (lateral_ok(a,above_left,left_top) || b==vacancy(a,1'b1)) && vacancy_accept(b,a,1'b1) && above_right[3:0]!=a[3:0]) begin t=vacancy(a,1'b1);b=lateral_state(a,1'b1);a=t;moved[0]=1;moved[1]=1;end
            if (!moved[2] && !moved[3] && fluid(c) && d[3:0]==AIR && !fall(c,below_left) && (lateral_ok(c,ia,left_mid) || d==vacancy(c,1'b1)) && vacancy_accept(d,c,1'b1) && ib[3:0]!=c[3:0]) begin t=vacancy(c,1'b1);d=lateral_state(c,1'b1);c=t;moved[2]=1;moved[3]=1;end
        end else begin
            if (!moved[0] && !moved[1] && fluid(b) && a[3:0]==AIR && !fall(b,d) && (lateral_ok(b,above_right,right_top) || a==vacancy(b,1'b0)) && vacancy_accept(a,b,1'b0) && above_left[3:0]!=b[3:0]) begin t=vacancy(b,1'b0);a=lateral_state(b,1'b0);b=t;moved[0]=1;moved[1]=1;end
            if (!moved[2] && !moved[3] && fluid(d) && c[3:0]==AIR && !fall(d,below_right) && (lateral_ok(d,ib,right_mid) || c==vacancy(d,1'b0)) && vacancy_accept(c,d,1'b0) && ia[3:0]!=d[3:0]) begin t=vacancy(d,1'b0);c=lateral_state(d,1'b0);d=t;moved[2]=1;moved[3]=1;end
        end
        if(!moved[0] && !fall(a,c))a=rest(a);
        if(!moved[1] && !fall(b,d))b=rest(b);
        if(!moved[2] && (c[3:0]==WATER || c[3:0]==FUEL))c=rest(c);
        if(!moved[3] && (d[3:0]==WATER || d[3:0]==FUEL))d=rest(d);
        if(!moved[2] && c[3:0]==SAND)begin
            if(fall(c,below_left))c={c[7:6]==3?2'd3:c[7:6]+2'd1,c[5:0]};else c=rest(c);
        end
        if(!moved[3] && d[3:0]==SAND)begin
            if(fall(d,below_right))d={d[7:6]==3?2'd3:d[7:6]+2'd1,d[5:0]};else d=rest(d);
        end
        oa=a; ob=b; oc=c; od=d;
    end
endmodule
`default_nettype wire
