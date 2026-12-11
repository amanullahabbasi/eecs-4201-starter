`timescale 1ns/1ps

// Self-checking testbench for div_rem_unit (DIV, DIVU, REM, REMU).
//
// What it proves, and why each part exists:
//   * Result: every answer is compared with an independent behavioural model
//     (SystemVerilog / and %, plus the two RISC-V exception rules).
//   * Latency: every answer must arrive in exactly the number of clocks the
//     design promises, so a "works but slow" regression is caught.
//   * Coverage: every (dividend length, divisor length) pair is exercised,
//     because the alignment shift and step count depend only on that pair.
//   * Protocol: done is a one-clock pulse, ready is low while busy or done,
//     a request that stays high through the done clock never launches twice,
//     back-to-back requests work, and reset cancels an operation.
//   * Exhaustive mode: with EXHAUSTIVE=1 and WIDTH=8 every operand pair is
//     tested for all four operations.
module div_rem_unit_tb #(
    parameter int WIDTH      = 32,  // operand width of the unit under test
    parameter int STEPS      = 2,   // quotient bits per clock of the unit under test
    parameter bit EXHAUSTIVE = 1'b0 // 1: test every operand pair (WIDTH <= 8)
);
    typedef logic [WIDTH-1:0] word_t;

    localparam word_t MOST_NEG = {1'b1, {(WIDTH - 1){1'b0}}};  // 0x8000_0000 at 32 bits
    localparam int    TIMEOUT  = 4 * WIDTH + 16;               // generous clock limit

    // ---- connections to the unit under test ----
    logic        clk = 1'b0;
    logic        rst = 1'b1;
    logic        start_i = 1'b0;
    logic        accept_i = 1'b1;
    logic [2:0]  funct3_i = '0;
    word_t       dividend_i = '0;
    word_t       divisor_i = '0;
    logic        ready_o, busy_o, done_o;
    word_t       result_o;

    always #5 clk = ~clk;

    div_rem_unit #(.WIDTH(WIDTH), .STEPS(STEPS)) dut (
        .clk(clk), .rst(rst), .start_i(start_i), .funct3_i(funct3_i),
        .dividend_i(dividend_i), .divisor_i(divisor_i), .accept_i(accept_i),
        .ready_o(ready_o), .busy_o(busy_o), .done_o(done_o), .result_o(result_o)
    );

    // ---- bookkeeping ----
    int  errors = 0;                 // Total failed checks
    int  cases = 0;                  // Operations checked
    int  lat_max = 0;                // Longest occupancy seen
    longint lat_sum = 0;             // For the mean
    bit  seen [0:WIDTH][0:WIDTH];    // Magnitude-length pairs exercised
    bit cache_valid = 1'b0;
    word_t cached_a, cached_b;
    bit cached_signed;

    // ---- helpers ----
    function automatic int bit_length(input word_t value);
        bit_length = 0;
        for (int i = 0; i < WIDTH; i++) if (value[i]) bit_length = i + 1;
    endfunction

    function automatic word_t magnitude(input logic [2:0] op, input word_t value);
        magnitude = (!op[0] && value[WIDTH-1]) ? -value : value;
    endfunction

    // Independent expected answer.
    function automatic word_t reference_result(input logic [2:0] op, input word_t a, input word_t b);
        logic signed [WIDTH-1:0] sa, sb;
        sa = a;
        sb = b;
        if (b == '0) return op[1] ? a : '1;                              // divide by zero
        if (!op[0] && a == MOST_NEG && b == '1) return op[1] ? '0 : a;   // signed overflow
        case (op)
            3'b100:  return sa / sb;
            3'b101:  return a / b;
            3'b110:  return sa % sb;
            default: return a % b;
        endcase
    endfunction

    // Clocks the unit must occupy, counted from the accept clock to the done clock inclusive.
    function automatic int expected_latency(input logic [2:0] op, input word_t a, input word_t b);
        word_t ma, mb;
        word_t partial;
        int s;
        int decisions;
        if (cache_valid && cached_a == a && cached_b == b && cached_signed == !op[0]) return 2;
        if (b == '0 || (!op[0] && a == MOST_NEG && b == '1)) return 2;
        ma = magnitude(op, a);
        mb = magnitude(op, b);
        if (ma < mb) return 3;
        if ((mb & (mb - 1'b1)) == '0) return 4; // power-of-two shift/mask path
        s = bit_length(ma) - bit_length(mb);
        partial = ma;
        decisions = 0;
        for (int p = s; p >= 0; p--) begin
            if (partial >= (mb << p)) partial -= (mb << p);
            decisions++;
            if (decisions % STEPS == 0 && partial == '0 && p > 0)
                return 4 + decisions / STEPS;
        end
        return 4 + (s + STEPS) / STEPS;   // 4 + ceil((s + 1) / STEPS)
    endfunction

    // Report one failure without flooding the log.
    task automatic fail(input string what, input logic [2:0] op, input word_t a, input word_t b,
                        input word_t got, input word_t want, input int lat, input int want_lat);
        errors++;
        if (errors <= 12)
            $display("FAIL %s op=%b a=%h b=%h got=%h want=%h lat=%0d want_lat=%0d",
                     what, op, a, b, got, want, lat, want_lat);
    endtask

    // ---- protocol monitor (runs for the whole simulation) ----
    // Plain checks are used instead of immediate assertions because Verilator
    // ignores assertion action blocks unless built with --assert.
    task automatic check(input bit ok, input string what);
        if (!ok) begin
            errors++;
            if (errors <= 12) $display("FAIL protocol: %s", what);
        end
    endtask

    logic done_prev = 1'b0;
    logic accept_prev = 1'b0;
    always @(posedge clk) begin
        if (!rst) begin
            check(!(done_o && ready_o),     "ready is high while done");
            check(busy_o == !ready_o,       "busy is not the opposite of ready");
            check(!(done_prev && !accept_prev && !done_o), "unaccepted result was dropped");
        end
        done_prev <= done_o;
        accept_prev <= accept_i;
    end

    // ---- one operation: drive, wait for done, check result and latency ----
    // Leaves the testbench just after the clock edge that ends the done clock,
    // with the request inputs still driven, exactly like a stalled pipeline stage.
    task automatic issue(input logic [2:0] op, input word_t a, input word_t b);
        int edges;
        int lat;
        int want_lat;
        word_t want;
        word_t got;
        funct3_i = op;
        dividend_i = a;
        divisor_i = b;
        start_i = 1'b1;
        want_lat = expected_latency(op, a, b);
        edges = 0;
        do begin
            @(posedge clk);
            #1;
            edges++;
        end while (!done_o && edges < TIMEOUT);
        lat = edges + 1;
        want = reference_result(op, a, b);
        got = result_o;
        cases++;
        lat_sum += longint'(lat);
        if (lat > lat_max) lat_max = lat;
        if (!done_o)                fail("timeout", op, a, b, got, want, lat, want_lat);
        else if (got !== want)      fail("result", op, a, b, got, want, lat, want_lat);
        else if (lat != want_lat)   fail("latency", op, a, b, got, want, lat, want_lat);
        if (b != '0 && !(!op[0] && a == MOST_NEG && b == '1))
            seen[bit_length(magnitude(op, a))][bit_length(magnitude(op, b))] = 1'b1;
        cache_valid = 1'b1;
        cached_a = a;
        cached_b = b;
        cached_signed = !op[0];
        @(posedge clk);   // end of the done clock
        #1;
    endtask

    // Stop requesting and make sure nothing starts by itself.
    task automatic idle(input int clocks);
        start_i = 1'b0;
        repeat (clocks) begin
            @(posedge clk);
            #1;
            if (done_o || busy_o) begin
                errors++;
                $display("FAIL spurious activity while idle (done=%b busy=%b)", done_o, busy_o);
            end
        end
    endtask

    task automatic all_ops(input word_t a, input word_t b);
        for (int op = 4; op < 8; op++) issue(3'(op), a, b);
    endtask

    // Random value with exactly `len` significant bits, random sign.
    function automatic word_t random_of_length(input int len);
        word_t v;
        if (len == 0) return '0;
        v = word_t'(64'({$urandom(), $urandom()}));   // random bits, truncated to WIDTH
        v = (v >> (WIDTH - len)) | (word_t'(1) << (len - 1));
        v = v & ((len == WIDTH) ? '1 : ((word_t'(1) << len) - 1));
        return (($urandom() & 1) != 0) ? -v : v;
    endfunction

    word_t corner [0:15];
    int expected_pairs;
    int hit_pairs;
    word_t ra, rb, q;

    initial begin
        for (int i = 0; i <= WIDTH; i++) for (int j = 0; j <= WIDTH; j++) seen[i][j] = 1'b0;

        // ---- reset ----
        repeat (3) @(posedge clk);
        #1 rst = 1'b0;
        if (!ready_o) begin errors++; $display("FAIL not ready after reset"); end

        // ---- 1. directed corner values, every ordered pair, every operation ----
        corner[0] = 0;            corner[1] = 1;           corner[2] = 2;
        corner[3] = 3;            corner[4] = 7;           corner[5] = '1;
        corner[6] = '1 - 1;       corner[7] = MOST_NEG;    corner[8] = MOST_NEG + 1;
        corner[9] = MOST_NEG - 1; corner[10] = MOST_NEG >> 1; corner[11] = (MOST_NEG >> 1) + 1;
        corner[12] = word_t'(5);  corner[13] = word_t'(10); corner[14] = word_t'(100);
        corner[15] = {WIDTH{1'b0}} | 'h55;
        for (int i = 0; i < 16; i++) for (int j = 0; j < 16; j++) all_ops(corner[i], corner[j]);
        idle(6);

        // A completed result stays valid, stable, and busy under backpressure.
        start_i = 1'b0;
        accept_i = 1'b0;
        funct3_i = 3'b101;
        dividend_i = word_t'(1003);
        divisor_i = word_t'(7);
        start_i = 1'b1;
        do begin @(posedge clk); #1; end while (!done_o);
        for (int hold = 0; hold < 4; hold++) begin
            @(posedge clk); #1;
            check(done_o && busy_o && !ready_o, "held divider result lost valid status");
            check(result_o == word_t'(143), "held divider result changed");
        end
        start_i = 1'b0;
        accept_i = 1'b1;
        @(posedge clk); #1;
        check(ready_o && !done_o, "divider did not return idle after accept");
        idle(2);

        // Long exact quotients must finish before all aligned bits are scanned.
        issue(3'b101, word_t'(3) << (WIDTH - 4), word_t'(3));
        issue(3'b111, word_t'(3) << (WIDTH - 5), word_t'(3));
        idle(2);

        // Quotient/remainder sharing, signedness, and one-entry replacement.
        issue(3'b100, word_t'(1000), word_t'(7));
        issue(3'b110, word_t'(1000), word_t'(7));
        issue(3'b100, word_t'(1000), word_t'(7));
        issue(3'b101, word_t'(1000), word_t'(7));
        issue(3'b111, word_t'(1000), word_t'(7));
        issue(3'b101, word_t'(1001), word_t'(7));
        issue(3'b111, word_t'(1000), word_t'(7));
        idle(3);

        // ---- 2. every (dividend length, divisor length) pair, 2 samples each ----
        for (int la = 0; la <= WIDTH; la++)
            for (int lb = 0; lb <= WIDTH; lb++)
                for (int rep = 0; rep < 2; rep++)
                    all_ops(random_of_length(la), random_of_length(lb));
        idle(6);

        // ---- 3. structured: exact multiples, one below, one above, powers of two ----
        for (int n = 0; n < 400; n++) begin
            rb = random_of_length(1 + $urandom_range(WIDTH / 2, 1));
            q  = random_of_length(1 + $urandom_range(WIDTH / 2, 1));
            ra = rb * q;
            all_ops(ra, rb);
            all_ops(ra - 1, rb);
            all_ops(ra + 1, rb);
        end
        for (int k = 0; k < WIDTH; k++) begin
            all_ops(word_t'(1) << k, word_t'(1) << (k / 2));
            all_ops((word_t'(1) << k) - 1, word_t'(1) << (k / 2));
        end
        idle(6);

        // ---- 4. uniform random raw patterns, back to back ----
        for (int n = 0; n < 1500; n++) begin
            ra = word_t'($urandom());
            rb = word_t'($urandom());
            issue(3'(4 + (n % 4)), ra, rb);
        end
        idle(6);

        // ---- 5. protocol: non-divide funct3 never starts ----
        funct3_i = 3'b000;
        dividend_i = 100;
        divisor_i = 7;
        start_i = 1'b1;
        repeat (6) begin
            @(posedge clk);
            #1;
            if (busy_o || done_o) begin errors++; $display("FAIL non-divide funct3 started the unit"); end
        end
        start_i = 1'b0;

        // ---- 6. protocol: held request through the done clock must not launch twice ----
        issue(3'b101, word_t'(1000), word_t'(7));   // inputs stay driven after done
        idle(2 * WIDTH + 8);                        // any second launch would show up here

        // ---- 7. protocol: reset in the middle of an operation ----
        funct3_i = 3'b101;
        dividend_i = '1;
        divisor_i = word_t'(3);
        start_i = 1'b1;
        repeat (3) begin @(posedge clk); #1; end
        rst = 1'b1;
        start_i = 1'b0;
        repeat (2) begin @(posedge clk); #1; end
        rst = 1'b0;
        cache_valid = 1'b0;
        if (!ready_o || done_o) begin errors++; $display("FAIL reset did not return to idle"); end
        idle(WIDTH + 8);
        issue(3'b100, word_t'(-100), word_t'(7));   // unit still works afterwards
        idle(4);

        // ---- 8. exhaustive: every operand pair, every operation ----
        if (EXHAUSTIVE) begin
            for (int a = 0; a < (1 << WIDTH); a++)
                for (int b = 0; b < (1 << WIDTH); b++)
                    for (int op = 4; op < 8; op++)
                        issue(3'(op), word_t'(a), word_t'(b));
            idle(4);
        end

        // ---- coverage check: every pair with divisor length <= dividend length ----
        expected_pairs = WIDTH * (WIDTH + 1) / 2;
        hit_pairs = 0;
        for (int i = 1; i <= WIDTH; i++) for (int j = 1; j <= i; j++) if (seen[i][j]) hit_pairs++;
        if (hit_pairs != expected_pairs) begin
            errors++;
            $display("FAIL coverage: %0d of %0d length pairs hit", hit_pairs, expected_pairs);
        end

        $display("SUMMARY WIDTH=%0d STEPS=%0d cases=%0d length_pairs=%0d/%0d mean_lat=%0.2f max_lat=%0d errors=%0d",
                 WIDTH, STEPS, cases, hit_pairs, expected_pairs,
                 real'(lat_sum) / real'(cases), lat_max, errors);
        // A non-zero exit status makes make and CI fail when anything went wrong.
        if (errors != 0) $fatal(1, "TB FAIL: %0d errors", errors);
        $display("TB PASS");
        $finish;
    end

    // Safety net so a hung unit cannot stall a regression forever.
    initial begin
        #2_000_000_000;
        $fatal(1, "TB FAIL: watchdog expired");
    end
endmodule
