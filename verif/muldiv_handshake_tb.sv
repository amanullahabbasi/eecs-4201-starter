`timescale 1ns/1ps

// Both engines must hold a completed answer until the wrapper accepts it.
module muldiv_handshake_tb;
    logic clk = 1'b0;
    logic reset = 1'b1;
    logic start_i = 1'b0;
    logic accept_i = 1'b0;
    logic [2:0] funct3_i = '0;
    logic [31:0] rs1_i = '0, rs2_i = '0;
    logic ready_o, done_o;
    logic [31:0] result_o;
    int checks = 0;

    always #5 clk = ~clk;

    muldiv_unit dut (.*);

    task automatic check(input bit condition, input string message);
        checks++;
        if (!condition) $fatal(1, "FAIL %s", message);
    endtask

    task automatic held_result(input logic [2:0] op, input logic [31:0] a,
                               input logic [31:0] b, input logic [31:0] expected);
        int wait_clocks;
        @(negedge clk);
        funct3_i = op;
        rs1_i = a;
        rs2_i = b;
        check(ready_o, "wrapper not ready for a new request");
        start_i = 1'b1;
        @(posedge clk); #1;
        start_i = 1'b0;
        wait_clocks = 0;
        while (!done_o && wait_clocks < 80) begin
            @(posedge clk); #1;
            wait_clocks++;
        end
        check(done_o, "operation timed out");
        for (int i = 0; i < 4; i++) begin
            check(done_o && !ready_o, "result was dropped while accept was low");
            check(result_o == expected, "held result changed");
            @(posedge clk); #1;
        end
        @(negedge clk);
        accept_i = 1'b1;
        @(posedge clk); #1;
        check(!done_o && ready_o, "wrapper did not release accepted result");
        @(negedge clk);
        accept_i = 1'b0;
    endtask

    initial begin
        repeat (3) @(posedge clk);
        #1 reset = 1'b0;
        held_result(3'b000, 32'd13, 32'd7, 32'd91);   // MUL
        held_result(3'b101, 32'd1000, 32'd7, 32'd142); // DIVU
        held_result(3'b111, 32'd1000, 32'd7, 32'd6);   // cached REMU
        $display("HANDSHAKE PASS checks=%0d", checks);
        $finish;
    end
endmodule
