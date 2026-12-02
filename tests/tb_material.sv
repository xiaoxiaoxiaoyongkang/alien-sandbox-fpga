`timescale 1ns/1ps
module tb_material;
    reg [7:0] a,b,c,d;reg bias;reg lava_tick=1;
    wire [7:0] w,x,y,z;
    as_material dut(a,b,c,d,bias,w,x,y,z,8'd6,8'd6,8'd6,8'd6,8'd6,8'd6,8'd6,8'd6,8'd6,8'd6,lava_tick);
    integer i,j,k,l,p,t,old_count,new_count,cases_run;
    reg [7:0] vals[0:5];
    initial begin
        vals[0]=0;vals[1]=1;vals[2]=2;vals[3]=3;vals[4]=4;vals[5]=6;cases_run=0;
        for(i=0;i<6;i=i+1)for(j=0;j<6;j=j+1)for(k=0;k<6;k=k+1)for(l=0;l<6;l=l+1)for(p=0;p<2;p=p+1)begin
            a=vals[i];b=vals[j];c=vals[k];d=vals[l];bias=p;#1;
            if(^{w,x,y,z}===1'bx)$fatal(1,"unknown material");
            for(t=0;t<6;t=t+1) begin
                old_count=(a[3:0]==vals[t])+(b[3:0]==vals[t])+(c[3:0]==vals[t])+(d[3:0]==vals[t]);
                new_count=(w[3:0]==vals[t])+(x[3:0]==vals[t])+(y[3:0]==vals[t])+(z[3:0]==vals[t]);
                if(old_count!=new_count)$fatal(1,"mass not conserved");
            end
            if((a==2||a==6)&&w!=a)$fatal(1,"fixed A moved");
            if((b==2||b==6)&&x!=b)$fatal(1,"fixed B moved");
            if((c==2||c==6)&&y!=c)$fatal(1,"fixed C moved");
            if((d==2||d==6)&&z!=d)$fatal(1,"fixed D moved");
            cases_run=cases_run+1;
        end
        a=3;b=6;c=0;d=6;bias=0;#1;if(w[3:0]!=3||w[7:6]==0||y!=0)$fatal(1,"sand failed gravity");
        a=8'h17;b=6;c=6;d=6;#1;if(w!=0)$fatal(1,"fire lifetime");
        a=4;b=6;c=5;d=6;#1;if(w!=0||y[3:0]!=1)$fatal(1,"quench");
        a=8;b=8'hf7;c=6;d=6;#1;if(w!=8'hf7)$fatal(1,"fuel ignition");
        a=9;b=5;c=6;d=6;#1;if(w!=9)$fatal(1,"lava bypassed bonded fire key");
        a=9;b=8'hf7;c=6;d=6;#1;if(w!=8'hf7)$fatal(1,"bonded fuel failed to ignite");
        a=3;b=1;c=1;d=0;#1;if(w!=3||z!=0)$fatal(1,"sand cut through a sealed rock corner");
        a=3;b=0;c=1;d=0;#1;if(w!=0||z[3:0]!=3)$fatal(1,"sand did not roll down an open slope");
        a=3;b=1;c=4;d=1;#1;if(w[3:0]!=3||y!=4)$fatal(1,"sand must sink through water");
        a=4;b=5;c=6;d=6;#1;if(w!=0||x[3:0]!=1)$fatal(1,"horizontal water-lava quench");
        a=5;b=4;c=6;d=6;#1;if(w[3:0]!=1||x!=0)$fatal(1,"reversed horizontal quench");
        a=4;b=5;c=5;d=6;#1;
        // The unquenched lava may flow into the consumed water's air cell.
        if(((w[3:0]==1)+(x[3:0]==1)+(y[3:0]==1)+(z[3:0]==1))!=1 || ((w[3:0]==5)+(x[3:0]==5)+(y[3:0]==5)+(z[3:0]==5))!=1)
            $fatal(1,"water reused for two lava reactions");
        a=4;b=8'h35;c=6;d=6;#1;if(w!=0||x[3:0]!=1)$fatal(1,"viscous lava must still quench");
        a=5;b=6;c=0;d=6;#1;if(y[3:0]!=5 || y[7:4]==0)$fatal(1,"lava fall must carry viscosity state");
        lava_tick=0;a=8'h85;b=6;c=0;d=6;#1;if(w[3:0]!=5||y!=0)$fatal(1,"lava viscosity cooldown ignored");
        $display("MATERIAL_PASS exhaustive_inert_cases=%0d",cases_run);$finish;
    end
endmodule
