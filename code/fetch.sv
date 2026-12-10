/*
 * Module: fetch
 *
 * Description: Fetch stage
 *
 */
`include "constants.svh"

module fetch #(
    parameter int DWIDTH=32,
    parameter int AWIDTH=32,
    parameter int BASEADDR=32'h01000000
    )(
	// inputs
	input logic clk,
	input logic rst,
  input logic [AWIDTH - 1:0] next_pc_i,
  input logic pc_en_i,
  input logic jump_branch_i,
	// outputs
	output logic [AWIDTH - 1:0] pc_o,
  output logic [DWIDTH - 1:0] insn_o
);

    logic [AWIDTH - 1:0] pc;  // Set by reset below (no initial value: not synthesizable)
    assign pc_o = (rst) ? '0 : pc;

    always_ff @(posedge clk) begin
        if (rst) pc <= BASEADDR;
        else if (pc_en_i) begin
            pc <= jump_branch_i ? next_pc_i : next_pc_i + 32'd4;
        end
    end

endmodule : fetch


