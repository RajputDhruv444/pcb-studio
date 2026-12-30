`timescale 1ns/1ps
module bench;
 reg a, b;
 wire y;
 gate2 dut(a,b,y);
 integer i;
 initial begin
   $dumpfile("gate.vcd");
   $dumpvars(0,bench);
   for (i=0;i<4;i=i+1) begin
     {a,b}=i[1:0]; #10;
     if (y !== (i==3)) $fatal(1,"truth table mismatch");
     $display("%b%b %b",a,b,y);
   end
   $finish;
 end
endmodule
