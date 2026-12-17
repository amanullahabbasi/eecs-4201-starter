// testbench for the multiplier (mul_iter)
// every test multiplies numbers and checks the answer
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

    // multiply two n x n matrices filled with numbers from -100 to 100
    // and count how many spots in the answer are wrong
    int A [20][20];
    int B [20][20];

    task matrix(input int n);
        int sum, expected, wrong;
        wrong = 0;

        for (int row = 0; row < n; row++)
            for (int col = 0; col < n; col++) begin
                A[row][col] = $urandom_range(0, 200) - 100;
                B[row][col] = $urandom_range(0, 200) - 100;
            end

        // each spot is a row of A times a column of B
        for (int row = 0; row < n; row++)
            for (int col = 0; col < n; col++) begin
                sum = 0;
                expected = 0;
                for (int k = 0; k < n; k++) begin
                    multiply(`F3_MUL, A[row][k], B[k][col]);
                    sum = sum + result_o;
                    expected = expected + A[row][k] * B[k][col];
                end
                if (sum != expected) wrong++;
            end

        $display("%0dx%0d matrix", n, n);
        check(wrong, 0);
    endtask


    initial begin
        int sum;
        int answer;
        int a, b;
        int wrong;
        logic [31:0] top, bottom, carry;
        longint product;

        $dumpfile("mul_iter_tb.vcd");   // save the waveform
        $dumpvars(0, mul_iter_tb);

        repeat (2) @(negedge clk);      // reset first
        reset = 0;



        // 1. MUL
        // returns the bottom 32 bits of the answer

        $display("7 x 6");
        multiply(`F3_MUL, 7, 6);
        check(result_o, 42);

        $display("-3 x 4");
        multiply(`F3_MUL, -3, 4);
        check(result_o, -12);

        $display("4 x -3");
        multiply(`F3_MUL, 4, -3);
        check(result_o, -12);

        $display("-3 x -4");
        multiply(`F3_MUL, -3, -4);
        check(result_o, 12);

        $display("-1 x -1");
        multiply(`F3_MUL, -1, -1);
        check(result_o, 1);

        $display("999 x 0");
        multiply(`F3_MUL, 999, 0);
        check(result_o, 0);

        $display("0 x 0");
        multiply(`F3_MUL, 0, 0);
        check(result_o, 0);

        $display("999 x 1");
        multiply(`F3_MUL, 999, 1);
        check(result_o, 999);

        // AAAAAAAA is 1010...1010, so it alternates between adding and skipping
        $display("AAAAAAAA x 3");
        multiply(`F3_MUL, 32'hAAAAAAAA, 3);
        check(result_o, 32'hFFFFFFFE);

        // one 1 bit in different spots, from low to high
        wrong = 0;
        for (int i = 3; i < 32; i += 7) begin
            multiply(`F3_MUL, 1, 32'b1 << i);
            if (result_o != (32'b1 << i)) wrong++;
        end
        $display("1 x a single bit in 5 different positions");
        check(wrong, 0);



        // 2. MULH
        // top 32 bits, both numbers are signed

        $display("MULH -3 x 5");
        multiply(`F3_MULH, -3, 5);
        check(result_o, 32'hFFFFFFFF);  // -15, so the top is all 1s

        $display("MULH 5 x -3");
        multiply(`F3_MULH, 5, -3);
        check(result_o, 32'hFFFFFFFF);

        $display("MULH -3 x -5");
        multiply(`F3_MULH, -3, -5);
        check(result_o, 32'h00000000);  // 15, so the top is all 0s

        $display("MULH -1 x -1");
        multiply(`F3_MULH, -1, -1);
        check(result_o, 32'h00000000);



        // 3. MULHU
        // top 32 bits, both numbers are unsigned

        $display("MULHU FFFFFFFF x FFFFFFFF");
        multiply(`F3_MULHU, 32'hFFFFFFFF, 32'hFFFFFFFF);
        check(result_o, 32'hFFFFFFFE);

        // -2 is FFFFFFFE, which is a huge number when it's unsigned
        $display("MULHU FFFFFFFE x 7");
        multiply(`F3_MULHU, 32'hFFFFFFFE, 7);
        check(result_o, 32'h00000006);

        $display("MULHU AAAAAAAA x 3");
        multiply(`F3_MULHU, 32'hAAAAAAAA, 3);
        check(result_o, 32'h00000001);



        // 4. MULHSU
        // top 32 bits, first number is signed and second is unsigned

        $display("MULHSU -1 x FFFFFFFF");
        multiply(`F3_MULHSU, -1, 32'hFFFFFFFF);
        check(result_o, 32'hFFFFFFFF);

        // same two numbers both ways around, only the first one can be negative
        $display("MULHSU -2 x 7");
        multiply(`F3_MULHSU, -2, 7);
        check(result_o, 32'hFFFFFFFF);

        $display("MULHSU 7 x -2");
        multiply(`F3_MULHSU, 7, -2);
        check(result_o, 32'h00000006);

        $display("MULHSU 80000000 x FFFFFFFF");
        multiply(`F3_MULHSU, 32'h80000000, 32'hFFFFFFFF);
        check(result_o, 32'h80000000);



        // 5. BIGGEST POSITIVE AND MOST NEGATIVE NUMBERS
        // 7FFFFFFF is the biggest positive number
        // 80000000 is the most negative, it has no positive version in 32 bits

        $display("7FFFFFFF squared, bottom half");
        multiply(`F3_MUL, 32'h7FFFFFFF, 32'h7FFFFFFF);
        check(result_o, 32'h00000001);

        $display("7FFFFFFF squared, top half");
        multiply(`F3_MULH, 32'h7FFFFFFF, 32'h7FFFFFFF);
        check(result_o, 32'h3FFFFFFF);

        $display("80000000 squared, bottom half");
        multiply(`F3_MUL, 32'h80000000, 32'h80000000);
        check(result_o, 32'h00000000);

        $display("80000000 squared, top half");
        multiply(`F3_MULH, 32'h80000000, 32'h80000000);
        check(result_o, 32'h40000000);

        $display("80000000 x -1, bottom half");
        multiply(`F3_MUL, 32'h80000000, -1);
        check(result_o, 32'h80000000);

        $display("80000000 x -1, top half");
        multiply(`F3_MULH, 32'h80000000, -1);
        check(result_o, 32'h00000000);

        $display("80000000 x 1, top half");
        multiply(`F3_MULH, 32'h80000000, 1);
        check(result_o, 32'hFFFFFFFF);

        $display("80000000 x 7FFFFFFF, top half");
        multiply(`F3_MULH, 32'h80000000, 32'h7FFFFFFF);
        check(result_o, 32'hC0000000);



        // 6. MATRIX MULTIPLICATION

        // start with a 2x2 we can check by hand
        //   | 1 2 |   | 5 6 |   | 19 22 |
        //   | 3 4 | x | 7 8 | = | 43 50 |

        $display("2x2 top left: 1*5 + 2*7");
        multiply(`F3_MUL, 1, 5);   sum = result_o;
        multiply(`F3_MUL, 2, 7);   sum = sum + result_o;
        check(sum, 19);

        $display("2x2 top right: 1*6 + 2*8");
        multiply(`F3_MUL, 1, 6);   sum = result_o;
        multiply(`F3_MUL, 2, 8);   sum = sum + result_o;
        check(sum, 22);

        $display("2x2 bottom left: 3*5 + 4*7");
        multiply(`F3_MUL, 3, 5);   sum = result_o;
        multiply(`F3_MUL, 4, 7);   sum = sum + result_o;
        check(sum, 43);

        $display("2x2 bottom right: 3*6 + 4*8");
        multiply(`F3_MUL, 3, 6);   sum = result_o;
        multiply(`F3_MUL, 4, 8);   sum = sum + result_o;
        check(sum, 50);

        // then bigger ones, checked against the normal * operator
        matrix(5);
        matrix(10);
        matrix(16);
        matrix(20);



        // 7. FACTORIALS

        $display("factorial of 5");
        answer = 1;
        for (int i = 2; i <= 5; i++) begin
            multiply(`F3_MUL, answer, i);
            answer = result_o;
        end
        check(answer, 120);

        // 12! is the biggest one that fits in 32 bits
        $display("factorial of 12");
        answer = 1;
        for (int i = 2; i <= 12; i++) begin
            multiply(`F3_MUL, answer, i);
            answer = result_o;
        end
        check(answer, 479001600);

        // 13! = 0x00000001_7328CC00, so now we need both halves
        $display("factorial of 13, top half");
        multiply(`F3_MULHU, 479001600, 13);
        check(result_o, 32'h00000001);

        $display("factorial of 13, bottom half");
        multiply(`F3_MUL, 479001600, 13);
        check(result_o, 32'h7328CC00);

        // 20! = 0x21C3677C_82B40000
        // whatever spills out of the bottom half gets added to the top half
        top = 0;
        bottom = 1;
        for (int i = 2; i <= 20; i++) begin
            multiply(`F3_MULHU, bottom, i);
            carry = result_o;
            multiply(`F3_MUL, top, i);
            top = result_o + carry;
            multiply(`F3_MUL, bottom, i);
            bottom = result_o;
        end

        $display("factorial of 20, top half");
        check(top, 32'h21C3677C);
        $display("factorial of 20, bottom half");
        check(bottom, 32'h82B40000);



        // 8. RANDOM NUMBERS
        // 5 random pairs for each instruction, compared against the * operator

        wrong = 0;
        for (int i = 0; i < 5; i++) begin
            a = $urandom();
            b = $urandom();
            multiply(`F3_MUL, a, b);
            if (result_o != a * b) wrong++;
        end
        $display("random MUL");
        check(wrong, 0);

        wrong = 0;
        for (int i = 0; i < 5; i++) begin
            a = $urandom();
            b = $urandom();
            product = longint'($signed(a)) * longint'($signed(b));
            multiply(`F3_MULH, a, b);
            if (result_o != product[63:32]) wrong++;
        end
        $display("random MULH");
        check(wrong, 0);

        wrong = 0;
        for (int i = 0; i < 5; i++) begin
            a = $urandom();
            b = $urandom();
            product = {32'b0, a} * {32'b0, b};
            multiply(`F3_MULHU, a, b);
            if (result_o != product[63:32]) wrong++;
        end
        $display("random MULHU");
        check(wrong, 0);

        wrong = 0;
        for (int i = 0; i < 5; i++) begin
            a = $urandom();
            b = $urandom();
            product = longint'($signed(a)) * $signed({32'b0, b});
            multiply(`F3_MULHSU, a, b);
            if (result_o != product[63:32]) wrong++;
        end
        $display("random MULHSU");
        check(wrong, 0);



        // 9. HANDSHAKE AND RESET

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
