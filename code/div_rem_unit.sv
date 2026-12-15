`timescale 1ns/1ps
`include "constants.svh"

// Variable-latency radix-2^STEPS divider (STEPS quotient bits per clock).
//
// Method: long division with the divisor pre-aligned under the dividend.
//   1. SETUP shifts the divisor left by s = clz(divisor) - clz(dividend),
//      so its top bit lines up with the dividend's top bit.
//   2. RUN performs s+1 shift-subtract steps, STEPS of them per clock.
//   3. Invariant before every step: remainder < 2 * (shifted divisor).
//      That is why one compare-subtract per step is enough, the quotient is
//      exact, and the final remainder needs no correction or de-normalising.
//
// Occupancy of the execute stage (clocks from accept to done, inclusive):
//   matching completed operand pair     : 2
//   divide by zero / signed overflow : 2
//   |dividend| < |divisor|           : 3
//   power-of-two |divisor|           : 4
//   otherwise                        : at most 4 + ceil((s + 1) / STEPS)
// Exact division can finish earlier after a group of STEPS decisions.
module div_rem_unit #(
    parameter int WIDTH = 32,  // operand width (32 in the core, 8 in the exhaustive test)
    parameter int STEPS = 2    // quotient bits retired per clock (1 to 4)
) (
    input  logic             clk,         // Advances the divider by one clock
    input  logic             rst,         // Synchronous reset, cancels any request
    input  logic             start_i,     // Requests a new operation (level)
    input  logic             accept_i,    // Receiver takes the valid result
    input  logic [2:0]       funct3_i,    // Selects DIV, DIVU, REM or REMU
    input  logic [WIDTH-1:0] dividend_i,  // Number being divided
    input  logic [WIDTH-1:0] divisor_i,   // Number dividing the dividend
    output logic             ready_o,     // Can accept a request
    output logic             busy_o,      // Operation in progress
    output logic             done_o,      // Result remains valid until accepted
    output logic [WIDTH-1:0] result_o     // Final quotient or remainder
);
    // Width of the step counter: must be able to hold the value WIDTH.
    localparam int CNT_W = $clog2(WIDTH + 1);

    // IDLE accepts, SETUP aligns, RUN divides, FINISH fixes sign, DONE reports.
    typedef enum logic [2:0] {IDLE, SETUP, RUN, FINISH, DONE} state_t;

    state_t state_d, state_q;              // Next and current control state
    logic [WIDTH-1:0] dividend_q, divisor_q;  // Operands saved at accept
    logic signed_q, want_rem_q;            // Saved operation type
    logic [WIDTH:0]   rem_d, rem_q;        // Partial remainder (one guard bit)
    logic [WIDTH-1:0] quo_d, quo_q;        // Quotient bits produced so far
    logic [WIDTH-1:0] aligned_d, aligned_q;  // Shifted divisor
    logic [CNT_W-1:0] left_d, left_q;      // Division steps still to do
    logic [WIDTH-1:0] result_d, result_q;  // Registered answer
    logic cache_valid_q;                    // One completed operand pair
    logic [WIDTH-1:0] cache_a_q, cache_b_q;
    logic cache_signed_q;
    logic [WIDTH-1:0] cache_quo_q, cache_rem_q;
    logic cache_hit;

    logic accept, accept_special;          // Request accepted, including defined special cases
    logic divisor_zero, signed_overflow;   // RISC-V defined-result conditions
    logic [WIDTH-1:0] special_result;      // Defined answer for those conditions
    logic [WIDTH-1:0] mag_a, mag_b;        // Operand magnitudes
    logic [CNT_W-1:0] clz_a, clz_b;        // Leading zeros of each magnitude
    logic [CNT_W-1:0] align_shift, steps_total;  // Alignment distance, step count
    logic a_lt_b;                          // Quotient is zero, remainder is dividend
    logic power_of_two_b;                  // Enables exact shift-and-mask division
    logic [CNT_W-1:0] power_shift;         // Position of the divisor's only set bit
    logic [WIDTH-1:0] power_quo, power_rem; // Fast-path unsigned magnitudes
    logic neg_quo, neg_rem;                // Signs to restore
    logic [WIDTH-1:0] final_result;        // Sign-corrected answer
    logic [WIDTH-1:0] final_quo, final_rem;
    logic [WIDTH:0]   rem_run;             // Remainder after the chained stages
    logic [WIDTH-1:0] quo_run;             // Quotient after the chained stages
    logic             active, fits;        // Stage has work / divisor fits
    logic             leave_run;           // Last RUN clock
    logic             exact_done;          // Remaining quotient decisions are zero

    // ---------------------------------------------------------------------
    // Helper: number of leading zero bits (WIDTH when the value is zero).
    // ---------------------------------------------------------------------
    function automatic logic [CNT_W-1:0] count_zeros(input logic [WIDTH-1:0] value);
        count_zeros = CNT_W'(WIDTH);                       // all-zero default
        for (int i = 0; i < WIDTH; i++)
            if (value[i]) count_zeros = CNT_W'(WIDTH - 1 - i);  // highest set bit wins
    endfunction

    // ---------------------------------------------------------------------
    // Request decoding (uses the raw inputs, only in the accept clock).
    // ---------------------------------------------------------------------
    // Zero divisor has defined RISC-V results.
    assign divisor_zero = (divisor_i == '0);
    // Most negative number divided by minus one overflows.
    assign signed_overflow = !funct3_i[`DIV_BIT_UNSIGNED] &&
                             (dividend_i == {1'b1, {(WIDTH - 1){1'b0}}}) &&
                             (divisor_i == '1);
    // A request is taken only when idle.
    assign accept = ready_o && start_i && funct3_i[`DIV_BIT_IS_DIVOP];
    // Both DIV/REM and DIVU/REMU share the same saved operand result.
    assign cache_hit = accept && cache_valid_q &&
                       (cache_a_q == dividend_i) && (cache_b_q == divisor_i) &&
                       (cache_signed_q == !funct3_i[`DIV_BIT_UNSIGNED]);
    // Defined special cases skip SETUP and RUN entirely.
    assign accept_special = accept && !cache_hit && (divisor_zero || signed_overflow);
    // Remainder: dividend (zero divisor) or 0 (overflow). Quotient: all ones or dividend.
    assign special_result = funct3_i[`DIV_BIT_WANT_REM] ?
                            (divisor_zero ? dividend_i : '0) :
                            (divisor_zero ? '1 : dividend_i);

    // ---------------------------------------------------------------------
    // Alignment (uses the saved operands, in SETUP).
    // ---------------------------------------------------------------------
    // Negate negative inputs of signed operations.
    assign mag_a = (signed_q && dividend_q[WIDTH-1]) ? (~dividend_q + 1'b1) : dividend_q;
    assign mag_b = (signed_q && divisor_q[WIDTH-1])  ? (~divisor_q + 1'b1)  : divisor_q;
    // Leading-zero counts give the alignment distance.
    assign clz_a = count_zeros(mag_a);
    assign clz_b = count_zeros(mag_b);
    // Valid only when the dividend is not smaller than the divisor.
    assign align_shift = clz_b - clz_a;
    // One step per quotient bit: s + 1.
    assign steps_total = align_shift + 1'b1;
    // Smaller dividend: quotient 0, remainder is the dividend itself.
    assign a_lt_b = (mag_a < mag_b);
    // Exact powers of two need a shift and mask instead of repeated subtraction.
    assign power_of_two_b = (mag_b != '0) && ((mag_b & (mag_b - 1'b1)) == '0);
    assign power_shift = CNT_W'(WIDTH - 1) - clz_b;
    assign power_quo = mag_a >> power_shift;
    assign power_rem = mag_a & (mag_b - 1'b1);

    // ---------------------------------------------------------------------
    // RUN: STEPS chained compare-subtract stages (stage j uses divisor >> j).
    // Blocking assignments in a loop let each stage see the previous stage's
    // result within the same clock. A stage with no step left passes through.
    // ---------------------------------------------------------------------
    always_comb begin
        {rem_run, quo_run} = {rem_q, quo_q};
        for (int j = 0; j < STEPS; j++) begin
            active = (left_q > CNT_W'(j));
            fits   = active && (rem_run >= {1'b0, aligned_q >> j});
            if (fits)   rem_run = rem_run - {1'b0, aligned_q >> j};
            if (active) quo_run = {quo_run[WIDTH-2:0], fits};
        end
    end

    // ---------------------------------------------------------------------
    // Sign restoration (uses the saved operands, in FINISH).
    // ---------------------------------------------------------------------
    // Quotient is negative when the signs differ.
    assign neg_quo = signed_q && (dividend_q[WIDTH-1] ^ divisor_q[WIDTH-1]);
    // Remainder takes the sign of the dividend.
    assign neg_rem = signed_q && dividend_q[WIDTH-1];
    // Pick quotient or remainder and negate if needed.
    assign final_rem = neg_rem ? (~rem_q[WIDTH-1:0] + 1'b1) : rem_q[WIDTH-1:0];
    assign final_quo = neg_quo ? (~quo_q + 1'b1) : quo_q;
    assign final_result = want_rem_q ? final_rem : final_quo;

    // ---------------------------------------------------------------------
    // Interface status.
    // ---------------------------------------------------------------------
    assign ready_o  = (state_q == IDLE);
    assign busy_o   = (state_q != IDLE);
    assign done_o   = (state_q == DONE);
    assign result_o = result_q;

    // ---------------------------------------------------------------------
    // Control state machine.
    // ---------------------------------------------------------------------
    // The step counter says this clock finishes the division.
    assign leave_run = (left_q <= CNT_W'(STEPS));
    // A zero partial remainder cannot support another subtraction. The
    // unprocessed lower quotient positions are therefore all zero.
    assign exact_done = (state_q == RUN) && !leave_run && (rem_run == '0);

    // Choose between two states (keeps the state machine below short).
    function automatic state_t pick(input logic cond, input state_t yes, input state_t no);
        if (cond) pick = yes;
        else      pick = no;
    endfunction

    // Next state: powers of two skip RUN but still use FINISH for sign correction.
    always_comb begin
        case (state_q)
            IDLE:    state_d = pick(cache_hit || accept_special, DONE, pick(accept, SETUP, IDLE));
            SETUP:   state_d = pick(a_lt_b, DONE, pick(power_of_two_b, FINISH, RUN));
            RUN:     state_d = pick(leave_run || exact_done, FINISH, RUN);
            FINISH:  state_d = DONE;
            DONE:    state_d = pick(accept_i, IDLE, DONE);
            default: state_d = IDLE;
        endcase
    end

    // Synchronous reset returns the unit to idle.
    always_ff @(posedge clk) begin
        if (rst) state_q <= IDLE;
        else     state_q <= state_d;
    end

    // ---------------------------------------------------------------------
    // Saved operands: loaded once at accept, stable until the next accept.
    // ---------------------------------------------------------------------
    always_ff @(posedge clk) begin
        if (rst)         {dividend_q, divisor_q} <= '0;
        else if (accept) {dividend_q, divisor_q} <= {dividend_i, divisor_i};
    end

    // Saved operation type: signed or unsigned, quotient or remainder.
    always_ff @(posedge clk) begin
        if (rst)         {signed_q, want_rem_q} <= '0;
        else if (accept) {signed_q, want_rem_q} <= {!funct3_i[`DIV_BIT_UNSIGNED], funct3_i[`DIV_BIT_WANT_REM]};
    end

    // Publish a pair only after both arithmetic results are known. A miss
    // replaces the sole entry; a hit leaves the entry available for reuse.
    always_ff @(posedge clk) begin
        if (rst) begin
            cache_valid_q <= 1'b0;
            cache_a_q <= '0;
            cache_b_q <= '0;
            cache_signed_q <= 1'b0;
            cache_quo_q <= '0;
            cache_rem_q <= '0;
        end else if (accept_special) begin
            cache_valid_q <= 1'b1;
            cache_a_q <= dividend_i;
            cache_b_q <= divisor_i;
            cache_signed_q <= !funct3_i[`DIV_BIT_UNSIGNED];
            cache_quo_q <= divisor_zero ? '1 : dividend_i;
            cache_rem_q <= divisor_zero ? dividend_i : '0;
        end else if (state_q == SETUP && a_lt_b) begin
            cache_valid_q <= 1'b1;
            cache_a_q <= dividend_q;
            cache_b_q <= divisor_q;
            cache_signed_q <= signed_q;
            cache_quo_q <= '0;
            cache_rem_q <= dividend_q;
        end else if (state_q == FINISH) begin
            cache_valid_q <= 1'b1;
            cache_a_q <= dividend_q;
            cache_b_q <= divisor_q;
            cache_signed_q <= signed_q;
            cache_quo_q <= final_quo;
            cache_rem_q <= final_rem;
        end
    end

    // ---------------------------------------------------------------------
    // Working registers: SETUP loads them, RUN advances them.
    // ---------------------------------------------------------------------
    // Remainder starts as the dividend.
    always_comb begin
        case (state_q)
            SETUP:   rem_d = {1'b0, power_of_two_b ? power_rem : mag_a};
            RUN:     rem_d = rem_run;
            default: rem_d = rem_q;
        endcase
    end

    // Quotient starts empty and gains one bit per step.
    always_comb begin
        case (state_q)
            SETUP:   quo_d = power_of_two_b ? power_quo : '0;
            RUN:     quo_d = exact_done ? (quo_run << (left_q - CNT_W'(STEPS))) : quo_run;
            default: quo_d = quo_q;
        endcase
    end

    // Divisor starts under the dividend's top bit and moves down STEPS per clock.
    always_comb begin
        case (state_q)
            SETUP:   aligned_d = mag_b << align_shift;
            RUN:     aligned_d = aligned_q >> STEPS;
            default: aligned_d = aligned_q;
        endcase
    end

    // Step counter starts at s + 1 and counts down STEPS per clock.
    always_comb begin
        case (state_q)
            SETUP:   left_d = steps_total;
            RUN:     left_d = (leave_run || exact_done) ? '0 : (left_q - CNT_W'(STEPS));
            default: left_d = left_q;
        endcase
    end

    // Remainder and quotient registers.
    always_ff @(posedge clk) begin
        if (rst) {rem_q, quo_q} <= '0;
        else     {rem_q, quo_q} <= {rem_d, quo_d};
    end

    // Divisor and step-counter registers.
    always_ff @(posedge clk) begin
        if (rst) {aligned_q, left_q} <= '0;
        else     {aligned_q, left_q} <= {aligned_d, left_d};
    end

    // ---------------------------------------------------------------------
    // Result register: written once per operation, before done is raised.
    // ---------------------------------------------------------------------
    always_comb begin
        result_d = result_q;
        if (cache_hit)                        result_d = funct3_i[`DIV_BIT_WANT_REM] ? cache_rem_q : cache_quo_q;
        else if (accept_special)             result_d = special_result;
        else if (state_q == SETUP && a_lt_b) result_d = want_rem_q ? dividend_q : '0;
        else if (state_q == FINISH)          result_d = final_result;
    end

    // Registered answer, held until the next operation.
    always_ff @(posedge clk) begin
        if (rst) result_q <= '0;
        else     result_q <= result_d;
    end
endmodule : div_rem_unit
