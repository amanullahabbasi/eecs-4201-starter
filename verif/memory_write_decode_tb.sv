`timescale 1ns/1ps
module memory_write_decode_tb;
  logic clk = 0, rst = 0, memren_i = 0, memwren_i = 0, insnen_i = 0;
  logic [31:0] pc_i = 0, addr_i = 0, data_i = 0;
  logic [3:0] bytelane_i = 0;
  logic [31:0] insn_o, data_o;
  logic [31:0] expected [0:255];

  main_memory dut (.*);

  task automatic write_at(input logic [31:0] byte_addr,
                          input logic [31:0] value,
                          input logic [3:0] lanes);
    addr_i = byte_addr;
    data_i = value;
    bytelane_i = lanes;
    memwren_i = 1;
    #5 clk = 1;
    #1 clk = 0;
    memwren_i = 0;
    if ((byte_addr >> 2) < 256) begin
      for (int lane = 0; lane < 4; lane++)
        if (lanes[lane]) expected[byte_addr >> 2][(lane*8)+:8] = value[(lane*8)+:8];
    end
    #1;
  endtask

  task automatic check_all;
    memren_i = 1;
    for (int word = 0; word < 256; word++) begin
      addr_i = 32'(word*4);
      #1;
      if (data_o !== expected[word])
        $fatal(1, "word %0d got %h expected %h", word, data_o, expected[word]);
    end
    memren_i = 0;
  endtask

  initial begin
    for (int word = 0; word < 256; word++) write_at(32'(word*4), 0, 4'hf);
    write_at(0, 32'h12345678, 4'hf);
    write_at(32'd1020, 32'h89abcdef, 4'hf);
    for (int n = 0; n < 500; n++)
      write_at(32'(($urandom % 256)*4), $urandom, 4'($urandom));
    if ($test$plusargs("CHECK_INVALID")) begin
      write_at(32'd1024, 32'hffffffff, 4'hf);
      write_at(32'h80000000, 32'hffffffff, 4'hf);
    end
    check_all();
    $display("PASS: 500 masked writes and boundaries; invalid check=%0d", $test$plusargs("CHECK_INVALID"));
    $finish;
  end
endmodule
