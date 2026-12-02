module text_bounds(input[9:0] x,y,left,top,input[4:0] columns,input large_text,input[127:0] message,output bad);
wire[6:0] ch;wire[2:0] row,col;wire valid,sx,sy;
as_text_layout dut(x,y,left,top,columns,large_text,message,ch,row,col,valid,sx,sy);
wire[10:0] dx={1'b0,x}-{1'b0,left},dy={1'b0,y}-{1'b0,top};
assign bad=valid && (x<left || y<top || columns==0 ||
 (large_text?(dy>=24 || dx>=columns*18):(dy>=16 || dx>=columns*12)) ||
 (large_text?row!=dy/3:row!=dy/2) || col>=6);
endmodule
