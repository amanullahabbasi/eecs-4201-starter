`timescale 1ns/1ps

// Type an operation and decimal operands with +OP=, +A=, and +B=.
// This checks one request against the RV32M architectural result.
module div_rem_live_tb;
    logic clk = 1'b0;
    logic rst = 1'b1;
    logic start_i = 1'b0;
    logic accept_i = 1'b0;
    logic [2:0] funct3_i;
    logic [31:0] dividend_i, divisor_i;
    logic ready_o, busy_o, done_o;
    logic [31:0] result_o;

    always #5 clk = ~clk;

    div_rem_unit dut (
        .clk(clk), .rst(rst), .start_i(start_i), .accept_i(accept_i),
        .funct3_i(funct3_i), .dividend_i(dividend_i), .divisor_i(divisor_i),
        .ready_o(ready_o), .busy_o(busy_o), .done_o(done_o), .result_o(result_o)
    );

    function automatic logic [31:0] expected_result(
        input logic [2:0] op, input logic [31:0] a, b
    );
        logic signed [31:0] sa, sb;
        sa = a;
        sb = b;
        if (b == 0) return op[1] ? a : 32'hffff_ffff;
        if (!op[0] && a == 32'h8000_0000 && b == 32'hffff_ffff)
            return op[1] ? 32'b0 : a;
        case (op)
            3'b100:  return sa / sb;
            3'b101:  return a / b;
            3'b110:  return sa % sb;
            default: return a % b;
        endcase
    endfunction

    string op_name;
    longint signed a_input, b_input;
    logic [31:0] want;
    int cycles;

    initial begin
        if (!$value$plusargs("OP=%s", op_name)) op_name = "DIV";
        if (!$value$plusargs("A=%d", a_input) ||
            !$value$plusargs("B=%d", b_input))
            $fatal(1, "Use +OP=DIV|DIVU|REM|REMU +A=<decimal> +B=<decimal>");
        if (a_input < -64'sd2147483648 || a_input > 64'sd4294967295 ||
            b_input < -64'sd2147483648 || b_input > 64'sd4294967295)
            $fatal(1, "Each input must fit a signed or unsigned 32-bit word");

        case (op_name)
            "DIV":  funct3_i = 3'b100;
            "DIVU": funct3_i = 3'b101;
            "REM":  funct3_i = 3'b110;
            "REMU": funct3_i = 3'b111;
            default: $fatal(1, "Unknown operation %s", op_name);
        endcase
        dividend_i = a_input[31:0];
        divisor_i = b_input[31:0];
        want = expected_result(funct3_i, dividend_i, divisor_i);

        repeat (2) @(negedge clk);
        rst = 1'b0;
        if (!ready_o) $fatal(1, "Divider not ready after reset");
        start_i = 1'b1;
        @(posedge clk);
        #1;
        start_i = 1'b0;
        cycles = 1;
        while (!done_o && cycles < 80) begin
            @(posedge clk);
            #1;
            cycles++;
        end
        if (!done_o) $fatal(1, "Divider timed out");
        if (result_o !== want) $fatal(1, "Wrong answer: got %0d, expected %0d", result_o, want);

        if (funct3_i[0])
            $display("%s %0d, %0d => %0d (unsigned); %0d execute-stage clocks", op_name,
                     dividend_i, divisor_i, result_o, cycles + 1);
        else
            $display("%s %0d, %0d => %0d (signed); %0d execute-stage clocks", op_name,
                     $signed(dividend_i), $signed(divisor_i), $signed(result_o), cycles + 1);

        // The answer must remain valid until the wrapper accepts it.
        repeat (2) begin
            @(posedge clk);
            #1;
            if (!done_o || result_o !== want)
                $fatal(1, "Unaccepted result was lost");
        end
        accept_i = 1'b1;
        @(posedge clk);
        #1;
        if (!ready_o || done_o) $fatal(1, "Divider did not return to idle");
        $display("TB PASS");
        $finish;
    end
endmodule
