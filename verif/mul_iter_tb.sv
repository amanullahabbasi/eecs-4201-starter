// testbench for the multiplier (mul_iter)
// every test multiplies two numbers and checks the answer
`include "constants.svh"

module mul_iter_tb;


    // SETUP

    logic clk = 0;
    always #5 clk = ~clk;       // clock

    logic        reset = 1;
    logic        start_i = 0;
    logic        accept_i = 0;
    logic [2:0]  funct3_i;
    logic [31:0] rs1_i, rs2_i;
    logic        ready_o, done_o;
    logic [31:0] result_o;

    mul_iter dut (.*);          // the multiplier we're testing

    int errors = 0;


    // HELPERS

    // give the multiplier two numbers
    task start(input [2:0] op, input [31:0] a, input [31:0] b);
        funct3_i = op;
        rs1_i = a;
        rs2_i = b;
        start_i = 1;
        @(negedge clk);
        start_i = 0;
    endtask

    // wait for it to finish, then take the answer
    task finish();
        wait (done_o);
        @(negedge clk);
        accept_i = 1;
        @(negedge clk);
        accept_i = 0;
    endtask

    // start and finish, the answer is left in result_o
    task multiply(input [2:0] op, input [31:0] a, input [31:0] b);
        start(op, a, b);
        finish();
    endtask

    // is the answer right?
    task check(input [31:0] got, input [31:0] expected);
        if (got == expected)
            $display("  pass");
        else begin
            $display("  FAIL: got %0d, expected %0d", $signed(got), $signed(expected));
            errors++;
        end
    endtask


    initial begin
        int sum;
        int answer;
        int a, b;

        $dumpfile("mul_iter_tb.vcd");   // save the waveform
        $dumpvars(0, mul_iter_tb);

        repeat (2) @(negedge clk);      // reset first
        reset = 0;



        // BASIC MULTIPLY

        $display("7 x 6");
        multiply(`F3_MUL, 7, 6);
        check(result_o, 42);

        $display("negative x positive");
        multiply(`F3_MUL, -3, 4);
        check(result_o, -12);

        $display("negative x negative");
        multiply(`F3_MUL, -3, -4);
        check(result_o, 12);



        // UPPER HALF INSTRUCTIONS
        // the full answer is 64 bits, these return the top 32

        $display("MULH (signed x signed)");
        multiply(`F3_MULH, -1, 1);
        check(result_o, 32'hFFFFFFFF);

        $display("MULHU (unsigned x unsigned)");
        multiply(`F3_MULHU, 32'hFFFFFFFF, 32'hFFFFFFFF);
        check(result_o, 32'hFFFFFFFE);

        $display("MULHSU (signed x unsigned)");
        multiply(`F3_MULHSU, -1, 32'hFFFFFFFF);
        check(result_o, 32'hFFFFFFFF);



        // EDGE CASES

        $display("times zero");
        multiply(`F3_MUL, 999, 0);
        check(result_o, 0);

        $display("times one");
        multiply(`F3_MUL, 999, 1);
        check(result_o, 999);

        $display("-1 x -1");
        multiply(`F3_MUL, -1, -1);
        check(result_o, 1);

        // 0x7FFFFFFF squared is 0x3FFFFFFF_00000001
        $display("biggest positive number squared, bottom half");
        multiply(`F3_MUL, 32'h7FFFFFFF, 32'h7FFFFFFF);
        check(result_o, 32'h00000001);

        $display("biggest positive number squared, top half");
        multiply(`F3_MULH, 32'h7FFFFFFF, 32'h7FFFFFFF);
        check(result_o, 32'h3FFFFFFF);

        // 0x80000000 squared is 0x40000000_00000000
        $display("most negative number squared, bottom half");
        multiply(`F3_MUL, 32'h80000000, 32'h80000000);
        check(result_o, 32'h00000000);

        $display("most negative number squared, top half");
        multiply(`F3_MULH, 32'h80000000, 32'h80000000);
        check(result_o, 32'h40000000);



        // MATRIX MULTIPLICATION
        //   | 1 2 |   | 5 6 |   | 19 22 |
        //   | 3 4 | x | 7 8 | = | 43 50 |
        // each spot is two multiplies added together

        $display("matrix top left: 1*5 + 2*7");
        multiply(`F3_MUL, 1, 5);   sum = result_o;
        multiply(`F3_MUL, 2, 7);   sum = sum + result_o;
        check(sum, 19);

        $display("matrix top right: 1*6 + 2*8");
        multiply(`F3_MUL, 1, 6);   sum = result_o;
        multiply(`F3_MUL, 2, 8);   sum = sum + result_o;
        check(sum, 22);

        $display("matrix bottom left: 3*5 + 4*7");
        multiply(`F3_MUL, 3, 5);   sum = result_o;
        multiply(`F3_MUL, 4, 7);   sum = sum + result_o;
        check(sum, 43);

        $display("matrix bottom right: 3*6 + 4*8");
        multiply(`F3_MUL, 3, 6);   sum = result_o;
        multiply(`F3_MUL, 4, 8);   sum = sum + result_o;
        check(sum, 50);



        // FACTORIAL
        // 5! = 1*2*3*4*5, each step uses the last answer

        $display("factorial of 5");
        answer = 1;
        for (int i = 2; i <= 5; i++) begin
            multiply(`F3_MUL, answer, i);
            answer = result_o;
        end
        check(answer, 120);



        // RANDOM NUMBERS
        // compare against the normal * operator

        for (int i = 1; i <= 20; i++) begin
            a = $urandom();
            b = $urandom();
            $display("random %0d", i);
            multiply(`F3_MUL, a, b);
            check(result_o, a * b);
        end



        // HANDSHAKE AND RESET

        $display("inputs change while it's busy");
        start(`F3_MUL, 7, 6);
        rs1_i = 100;            // should be ignored
        rs2_i = 100;
        finish();
        check(result_o, 42);

        $display("we take the answer late");
        start(`F3_MUL, 5, 5);
        repeat (30) @(negedge clk);
        check(result_o, 25);    // still holding it
        finish();

        $display("reset in the middle, then try again");
        start(`F3_MUL, 7, 6);
        repeat (3) @(negedge clk);
        reset = 1;
        @(negedge clk);
        reset = 0;
        multiply(`F3_MUL, 2, 3);
        check(result_o, 6);



        if (errors == 0)
            $display("ALL TESTS PASSED");
        else
            $fatal(1, "%0d TESTS FAILED", errors);
        $finish;
    end

endmodule
