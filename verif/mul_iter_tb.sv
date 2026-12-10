// Testbench for mul_iter (Radix-16, 4-bit shift-and-add multiplier)
// Basic, edge cases, walking-1 bit shifts, handshake/reset, 64-bit pairs, matmul, fibonacci, factorial, dot product, random
// Run: make tb-mul_iter_tb -C verif/

`include "constants.svh"
`timescale 1ns/1ps

module mul_iter_tb;

logic               clk      = 1'b0;    // clock, flips every 5ns (10ns period)
logic               reset    = 1'b1;    // 1 resets multiplier back to IDLE

logic               start_i  = 1'b0;    // 1 requests a new multiply
logic               ready_o;            // 1 when multiplier is in IDLE
logic [2:0]         funct3_i = 3'd0;    // selects MUL, MULH, MULHSU, or MULHU
logic [31:0]        rs1_i    = 32'd0;   // first operand
logic [31:0]        rs2_i    = 32'd0;   // second operand

logic               done_o;             // 1 when answer is ready in RESULT
logic               accept_i = 1'b0;    // 1 tells multiplier we took result_o
logic [31:0]        result_o;           // 32-bit answer from multiplier

int                 total_checks = 0;   // counts how many checks passed

always #5 clk = ~clk;

mul_iter dut (
    .clk      (clk),
    .reset    (reset),
    .start_i  (start_i),
    .ready_o  (ready_o),
    .funct3_i (funct3_i),
    .rs1_i    (rs1_i),
    .rs2_i    (rs2_i),
    .done_o   (done_o),
    .accept_i (accept_i),
    .result_o (result_o)
);

// reference answer using 64-bit math for all 4 multiply ops
// sa and sb sign-extend bit 31 to 64 bits for signed ops
// ub_s zero-extends b to 64 bits while staying signed so (sa * ub_s) is signed * unsigned for MULHSU
// >>> keeps the sign bit on shift right for signed upper halves, >> shifts in zeros for unsigned
function automatic logic [31:0] golden_mul(
    input logic [2:0]  op,
    input logic [31:0] a,
    input logic [31:0] b
);
    logic signed [63:0] sa;
    logic signed [63:0] sb;
    logic signed [63:0] ub_s;
    logic [63:0]        ua;
    logic [63:0]        ub;

    sa   = $signed({{32{a[31]}}, a});
    sb   = $signed({{32{b[31]}}, b});
    ub_s = $signed({32'b0, b});
    ua   = {32'b0, a};
    ub   = {32'b0, b};

    case (op)
        `F3_MUL:    return 32'(a * b);               // lower 32 bits
        `F3_MULH:   return 32'((sa * sb) >>> 32);    // signed * signed, upper 32 bits
        `F3_MULHSU: return 32'((sa * ub_s) >>> 32);  // signed * unsigned, upper 32 bits
        `F3_MULHU:  return 32'((ua * ub) >> 32);     // unsigned * unsigned, upper 32 bits
        default:    return 32'd0;
    endcase
endfunction

// runs one multiply handshake on mul_iter: start -> wait for done_o -> accept
// inputs change on negedge so they are settled before posedge samples them
// #1 after posedge lets flip-flops finish updating before we read ready_o, done_o, result_o
// if disturb_mid is 1, we scramble the inputs and pulse start_i during CALCULATE to check they are ignored
task automatic run_mul(
    input  logic [2:0]  op,
    input  logic [31:0] a,
    input  logic [31:0] b,
    output logic [31:0] out,
    input  int          hold_cycles = 0,
    input  bit          disturb_mid = 1'b0
);
    int cycles;

    assert (ready_o && !done_o)
        else $fatal(1, "not ready before op=%b a=%h b=%h", op, a, b);

    // put inputs on the bus and pulse start_i for one rising edge
    @(negedge clk);
    funct3_i = op;
    rs1_i    = a;
    rs2_i    = b;
    start_i  = 1'b1;
    @(posedge clk);
    #1;
    start_i  = 1'b0;

    // wait until done_o goes high
    // radix-16 takes 10 cycles: 1 in IDLE to latch, 8 in CALCULATE (bit_index 0-7), 1 in FINISH
    cycles = 1;
    while (!done_o && cycles < 20) begin
        if (disturb_mid && cycles == 2) begin
            // change inputs and pulse start_i while busy; mul_iter should ignore this
            @(negedge clk);
            start_i  = 1'b1;
            funct3_i = op ^ 3'b011;
            rs1_i    = ~a;
            rs2_i    = ~b;
        end else begin
            @(negedge clk);
            start_i  = 1'b0;
        end
        @(posedge clk);
        #1;
        cycles++;
    end
    start_i = 1'b0;

    assert (done_o && cycles == 10)
        else $fatal(1, "timeout or wrong cycle count (%0d) for op=%b a=%h b=%h",
                    cycles, op, a, b);

    out = result_o;

    // if hold_cycles > 0, keep accept_i low and check that result_o stays unchanged
    repeat (hold_cycles) begin
        @(posedge clk);
        #1;
        assert (done_o && result_o === out)
            else $fatal(1, "result changed before accept_i");
    end

    // pulse accept_i so mul_iter leaves RESULT and goes back to IDLE
    @(negedge clk);
    accept_i = 1'b1;
    @(posedge clk);
    #1;
    accept_i = 1'b0;

    assert (ready_o && !done_o)
        else $fatal(1, "did not go back to IDLE after accept_i");
endtask

// runs one multiply on mul_iter and compares it with golden_mul
task automatic check_mul(
    input logic [2:0]  op,
    input logic [31:0] a,
    input logic [31:0] b,
    input int          hold_cycles = 0,
    input bit          disturb_mid = 1'b0
);
    logic [31:0] got;
    logic [31:0] exp;

    exp = golden_mul(op, a, b);
    run_mul(op, a, b, got, hold_cycles, disturb_mid);

    assert (got === exp)
        else $fatal(1, "mismatch op=%b a=%h b=%h got=%h exp=%h", op, a, b, got, exp);

    total_checks++;
endtask

// runs MUL (low 32 bits) then MULH (high 32 bits) on the same operands
// combines {hi, lo} and checks it against the full 64-bit signed product
task automatic check_64bit_pair(
    input logic [31:0] a,
    input logic [31:0] b
);
    logic [31:0]        lo;
    logic [31:0]        hi;
    logic signed [63:0] got64;
    logic signed [63:0] exp64;

    run_mul(`F3_MUL,  a, b, lo);
    run_mul(`F3_MULH, a, b, hi);

    got64 = $signed({hi, lo});
    exp64 = $signed({{32{a[31]}}, a}) * $signed({{32{b[31]}}, b});

    assert (got64 === exp64)
        else $fatal(1, "64-bit pair mismatch a=%h b=%h got=%h exp=%h", a, b, got64, exp64);

    total_checks++;
endtask

initial begin
    logic [31:0] corners [0:7];         // boundary values for edge case tests
    logic [31:0] prod;                  // holds result from run_mul

    int mat_a [0:2][0:2];               // 3x3 left matrix
    int mat_b [0:2][0:2];               // 3x3 right matrix
    int mat_c [0:2][0:2];               // 3x3 hardware output matrix
    int exp_c [0:2][0:2];               // 3x3 expected output matrix

    int r00, r01, r10, r11;             // current 2x2 fibonacci matrix
    int n00, n01, n10, n11;             // next 2x2 fibonacci matrix
    int p0, p1;                         // temporary products for 2x2 step

    int fact;                           // running factorial product
    int vec_a [0:5];                    // first dot product vector
    int vec_b [0:5];                    // second dot product vector
    int dot_sum;                        // running dot product sum

    // save waveform file for gtkwave
    $dumpfile("mul_iter_tb.vcd");
    $dumpvars(0, mul_iter_tb);

    // hold reset for 2 rising clock edges so all registers start at 0 / IDLE
    repeat (2) @(posedge clk);
    #1;
    reset = 1'b0;

    // 1. basic cases
    // for MUL, lower 32 bits are the same for signed and unsigned in two's complement
    // for MULH(1, -1), 64-bit product is -1 so upper 32 bits are 0xFFFF_FFFF (-1)
    // for MULHU(1, -1), second input is 2^32-1 unsigned so product fits in low 32 bits and upper half is 0
    check_mul(`F3_MUL,     32'd0,   32'd0);
    check_mul(`F3_MUL,     32'd7,   32'd6);
    check_mul(`F3_MUL,    -32'd9,   32'd5);
    check_mul(`F3_MUL,    -32'd9,  -32'd5);
    check_mul(`F3_MULH,    32'd1,  -32'd1);
    check_mul(`F3_MULHSU, -32'd1,   32'd1);
    check_mul(`F3_MULHU,   32'd1,  -32'd1);
    $display("basic cases passed");

    // 2. edge cases: every pair of these 8 boundary values across all 4 ops (256 cases)
    // INT_MIN (0x8000_0000 = -2^31) is the hardest case because 0 - 0x8000_0000 is still 0x8000_0000,
    // which works since as an unsigned 32-bit magnitude it equals +2^31
    // MULH(INT_MIN, INT_MIN) = +2^62 -> upper 32 bits = 0x4000_0000
    // MULHU(0xFFFF_FFFF, 0xFFFF_FFFF) = (2^32 - 1)^2 -> upper 32 bits = 0xFFFF_FFFE
    corners[0] = 32'h0000_0000;         // 0
    corners[1] = 32'h0000_0001;         // 1
    corners[2] = 32'h0000_0002;         // 2
    corners[3] = 32'h7fff_ffff;         // INT_MAX (+2^31 - 1)
    corners[4] = 32'h8000_0000;         // INT_MIN (-2^31)
    corners[5] = 32'h8000_0001;         // INT_MIN + 1
    corners[6] = 32'hffff_fffe;         // -2
    corners[7] = 32'hffff_ffff;         // -1 signed, or UINT_MAX unsigned

    for (int op = 0; op < 4; op++) begin
        for (int i = 0; i < 8; i++) begin
            for (int j = 0; j < 8; j++) begin
                check_mul(op[2:0], corners[i], corners[j]);
            end
        end
    end
    $display("edge cases passed (256 boundary pairs)");

    // 3. walking-1 bit shifts across all 32 bit positions (128 cases)
    // shifts a single 1 bit from bit 0 to bit 31 so every 4-bit radix-16 chunk (0..3, 4..7, ..., 28..31)
    // and every add_value << 4 shift is checked individually
    for (int sh = 0; sh < 32; sh++) begin
        check_mul(`F3_MUL,    32'h1234_5678, (32'd1 << sh));
        check_mul(`F3_MULH,   32'h8765_4321, (32'd1 << sh));
        check_mul(`F3_MULHSU, 32'h8765_4321, (32'd1 << sh));
        check_mul(`F3_MULHU,  32'h8765_4321, (32'd1 << sh));
    end
    $display("walking-1 bit shift tests passed (128 cases)");

    // 4. handshake holding, mid-flight input disturbance, and mid-calculation reset
    // hold accept_i low for 3 cycles and scramble inputs during CALCULATE to check latching and RESULT hold
    check_mul(`F3_MULH,   32'h8000_0000, 32'h8000_0000, 3, 1'b1);
    check_mul(`F3_MULHSU, 32'h89ab_cdef, 32'hffff_0001, 2, 1'b1);

    // start a multiply, wait 3 cycles (middle of CALCULATE), then pull reset high
    // after reset drops, ready_o must be 1 and the next multiply (13 * 17) must not have leftover state
    @(negedge clk);
    funct3_i = `F3_MUL;
    rs1_i    = 32'd12345;
    rs2_i    = 32'd67890;
    start_i  = 1'b1;
    @(posedge clk);
    #1;
    start_i  = 1'b0;
    repeat (3) @(posedge clk);
    @(negedge clk);
    reset    = 1'b1;
    @(posedge clk);
    #1;
    reset    = 1'b0;

    assert (ready_o && !done_o)
        else $fatal(1, "reset did not cancel multiply");

    check_mul(`F3_MUL, 32'd13, 32'd17);
    $display("handshake, disturbance, and reset tests passed");

    // 5. full 64-bit signed product reconstruction using MUL + MULH back-to-back
    check_64bit_pair(32'sd123456789, -32'sd987654321);
    check_64bit_pair(32'h8000_0000,   32'h8000_0000);
    check_64bit_pair(32'h8000_0000,   32'hffff_ffff);
    check_64bit_pair(32'h7fff_ffff,   32'h7fff_ffff);
    $display("64-bit MUL + MULH pair tests passed");

    // 6. 3x3 signed matrix multiply (C = A * B)
    // each C[i][j] = sum over k of A[i][k] * B[k][j], using run_mul for all 27 multiplies
    // mixes positive, negative, and zero values
    mat_a[0][0] =  2; mat_a[0][1] = -3; mat_a[0][2] =  4;
    mat_a[1][0] =  0; mat_a[1][1] =  5; mat_a[1][2] = -1;
    mat_a[2][0] = -2; mat_a[2][1] =  1; mat_a[2][2] =  3;

    mat_b[0][0] =  1; mat_b[0][1] =  4; mat_b[0][2] = -2;
    mat_b[1][0] = -3; mat_b[1][1] =  2; mat_b[1][2] =  5;
    mat_b[2][0] =  6; mat_b[2][1] =  0; mat_b[2][2] = -1;

    exp_c[0][0] =  35; exp_c[0][1] =   2; exp_c[0][2] = -23;
    exp_c[1][0] = -21; exp_c[1][1] =  10; exp_c[1][2] =  26;
    exp_c[2][0] =  13; exp_c[2][1] =  -6; exp_c[2][2] =   6;

    for (int i = 0; i < 3; i++) begin
        for (int j = 0; j < 3; j++) begin
            mat_c[i][j] = 0;
            for (int k = 0; k < 3; k++) begin
                run_mul(`F3_MUL, mat_a[i][k], mat_b[k][j], prod);
                mat_c[i][j] = mat_c[i][j] + int'(prod);
            end
            assert (mat_c[i][j] == exp_c[i][j])
                else $fatal(1, "matmul mismatch at C[%0d][%0d]: got=%0d exp=%0d",
                            i, j, mat_c[i][j], exp_c[i][j]);
            total_checks++;
        end
    end
    $display("3x3 matrix multiply passed");

    // 7. fibonacci using 2x2 matrix multiply
    // standard fibonacci only adds, so we use [[1,1],[1,0]]^n = [[F(n+1), F(n)], [F(n), F(n-1)]]
    // starts from identity [[1,0],[0,1]] and multiplies by [[1,1],[1,0]] using 8 run_mul calls per step
    // checks F(10) = 55, F(15) = 610, and F(20) = 6765 in r01
    r00 = 1; r01 = 0; r10 = 0; r11 = 1;
    for (int step = 1; step <= 20; step++) begin
        run_mul(`F3_MUL, r00, 1, prod); p0 = int'(prod);
        run_mul(`F3_MUL, r01, 1, prod); p1 = int'(prod);
        n00 = p0 + p1;

        run_mul(`F3_MUL, r00, 1, prod); p0 = int'(prod);
        run_mul(`F3_MUL, r01, 0, prod); p1 = int'(prod);
        n01 = p0 + p1;

        run_mul(`F3_MUL, r10, 1, prod); p0 = int'(prod);
        run_mul(`F3_MUL, r11, 1, prod); p1 = int'(prod);
        n10 = p0 + p1;

        run_mul(`F3_MUL, r10, 1, prod); p0 = int'(prod);
        run_mul(`F3_MUL, r11, 0, prod); p1 = int'(prod);
        n11 = p0 + p1;

        r00 = n00; r01 = n01; r10 = n10; r11 = n11;

        if (step == 10) begin
            assert (r01 == 55) else $fatal(1, "F(10) mismatch: got=%0d", r01);
            total_checks++;
        end
        if (step == 15) begin
            assert (r01 == 610) else $fatal(1, "F(15) mismatch: got=%0d", r01);
            total_checks++;
        end
        if (step == 20) begin
            assert (r01 == 6765) else $fatal(1, "F(20) mismatch: got=%0d", r01);
            total_checks++;
        end
    end
    $display("fibonacci matrix test passed (F10=55, F15=610, F20=6765)");

    // 8. factorial and signed dot product
    // 12! = 479,001,600 is the largest factorial that fits in a signed 32-bit int (13! overflows)
    // each loop step feeds the previous hardware output straight back into run_mul
    fact = 1;
    for (int i = 2; i <= 12; i++) begin
        run_mul(`F3_MUL, fact, i, prod);
        fact = int'(prod);
    end
    assert (fact == 479001600) else $fatal(1, "12! mismatch: got=%0d", fact);
    total_checks++;

    // dot product = (12*-4) + (-7*-9) + (0*99) + (25*8) + (-100*-3) + (33*2) = 581
    vec_a[0] =  12; vec_a[1] = -7; vec_a[2] =  0; vec_a[3] = 25; vec_a[4] = -100; vec_a[5] = 33;
    vec_b[0] =  -4; vec_b[1] = -9; vec_b[2] = 99; vec_b[3] =  8; vec_b[4] =   -3; vec_b[5] =  2;

    dot_sum = 0;
    for (int i = 0; i < 6; i++) begin
        run_mul(`F3_MUL, vec_a[i], vec_b[i], prod);
        dot_sum = dot_sum + int'(prod);
    end
    assert (dot_sum == 581) else $fatal(1, "dot product mismatch: got=%0d exp=581", dot_sum);
    total_checks++;
    $display("factorial and dot product passed");

    // 9. random tests: 250 random 32-bit pairs per op (1000 total) checked against golden_mul
    // catches carry-chain or bit-alignment issues that hand-picked numbers might miss
    for (int op = 0; op < 4; op++) begin
        for (int i = 0; i < 250; i++) begin
            check_mul(op[2:0], $urandom, $urandom);
        end
    end
    $display("random tests passed (1000 cases)");

    $display("PASS: mul_iter_tb finished %0d checks", total_checks);
    $finish;
end

endmodule
