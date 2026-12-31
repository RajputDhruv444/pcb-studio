module logic3(input a,input b,input c,output y,output z);
  assign y = a ^ b ^ c;
  assign z = (a & b) | (c & (a ^ b));
endmodule
