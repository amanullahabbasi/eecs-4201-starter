`include "constants.svh"

`timescale 1ns/1ps

`ifndef TIMEOUT
  `define TIMEOUT 32'd10000
`endif

`ifndef RESET_CYCLES
  `define RESET_CYCLES 2
`endif


module top_tb;

   logic clk = 0;
   logic rst = 1;
   logic busy;
   always #1 clk = ~clk;

   localparam int DWIDTH = 32;
   localparam int AWIDTH = 32;

   rv_core #(
      .AWIDTH(AWIDTH),
      .DWIDTH(DWIDTH)
   ) hut (
      .clk(clk),
      .reset(rst),
      .busy(busy)
   );

   
   reg is_program = 0;
      
   logic [DWIDTH-1:0] first_test_register, second_test_register;
   string legacy_test_name;
   bit check_legacy_test;
   bit trace_mdu;

   initial check_legacy_test = $value$plusargs("LEGACY_TEST=%s", legacy_test_name);
   initial begin
      trace_mdu = $test$plusargs("TRACE_MDU");
      if (trace_mdu)
         $display("DIV_TRACE states: 0=IDLE 1=SETUP 2=RUN 3=FINISH 4=DONE");
   end

   assign first_test_register  = hut.register_file1.x[1];
   assign second_test_register = hut.register_file1.x[15];

   // Latency counters to delay checks until instructions reach Writeback
   int ecall_delay_cnt    = 0;
   int program_delay_cnt  = 0;
   localparam int PIPELINE_CYCLES = 5; // Adjust based on your pipeline depth

   always_ff @(negedge clk) begin
      // --- ECALL TRIGGER & DELAY ---
      if (hut.f_insn == 32'h00000073) begin
         ecall_delay_cnt <= PIPELINE_CYCLES;
      end 
      else if (ecall_delay_cnt > 1) begin
         ecall_delay_cnt <= ecall_delay_cnt - 1;
      end 
      else if (ecall_delay_cnt == 1) begin
         ecall_delay_cnt <= 0;
         $display("========== Simulation Completed! ==========");
         if (check_legacy_test ? legacy_test_pass() : (first_test_register == 1)) begin
            $display("Test Passed");
            print_metrics(); // Call the function to print metrics
         end else begin
            $display("Test Failed");
         end
         $display("========== Terminating Simulation due to ecall ==========");
         $finish;
      end

      // --- RET PROGRAM TRIGGER & DELAY ---
      if (hut.f_insn == 32'h00008067) is_program <= 1;

      if (is_program && (hut.register_file1.x[2] == 32'h01000000 + `MEM_DEPTH) && program_delay_cnt == 0) begin
         program_delay_cnt <= PIPELINE_CYCLES;
      end else if (program_delay_cnt > 1) begin
         program_delay_cnt <= program_delay_cnt - 1;
      end else if (program_delay_cnt == 1) begin
         program_delay_cnt <= 0;
         $display("========== Simulation Completed! ==========");
         if (second_test_register == 1) begin
            $display("Test Passed");
            print_metrics(); // Call the function to print metrics
         end else begin
            $display("Test Failed");
         end
         $display("========== Terminating Simulation due to program completion ==========");
         $finish;
      end
   end

   // Optional program-level divider trace for the live demonstration.
   always @(negedge clk) begin
      if (trace_mdu && !rst && (hut.x_mdusel && hut.id_ex_insn[14])) begin
         $display("DIV_TRACE cycle=%0d pc=%h op=%b a=%h b=%h state=%0d aligned=%h left=%0d rem=%h quo=%h stall=%b done=%b result=%h",
                  total_cycles, hut.id_ex_pc, hut.id_ex_insn[14:12],
                  hut.e_mdu1.divider.ready_o ? hut.e_rs1data : hut.e_mdu1.divider.dividend_q,
                  hut.e_mdu1.divider.ready_o ? hut.e_rs2data : hut.e_mdu1.divider.divisor_q,
                  hut.e_mdu1.divider.state_q, hut.e_mdu1.divider.aligned_q, hut.e_mdu1.divider.left_q,
                  hut.e_mdu1.divider.rem_q, hut.e_mdu1.divider.quo_q, hut.mdu_stall,
                  hut.e_mdu1.div_done, hut.e_mdu1.div_result);
      end
   end

   // The older pipeline programs predate the x1=1 pass convention.
   // Check their expected architectural register results instead.
   function automatic bit reg_matches(input int index, input logic [31:0] expected);
      if (hut.register_file1.x[index] !== expected) begin
         $display("%s: x%0d expected %08x, got %08x", legacy_test_name,
                  index, expected, hut.register_file1.x[index]);
         return 0;
      end
      return 1;
   endfunction

   function automatic bit legacy_test_pass();
      bit passed;
      passed = 1;
      case (legacy_test_name)
         "5-stage-pipeline": begin
            passed &= reg_matches(1, 10);
            passed &= reg_matches(2, 20);
            passed &= reg_matches(3, 30);
            passed &= reg_matches(4, 40);
            passed &= reg_matches(5, 50);
         end
         "br-taken": begin
            // The taken branch skips the writes to x3 and x4.
            passed &= reg_matches(3, 0);
            passed &= reg_matches(4, 0);
            passed &= reg_matches(5, 0);
            passed &= reg_matches(6, 0);
         end
         "load-use-stall", "wm-bypass-rs2-mem": begin
            passed &= reg_matches(2, 32'h010ffff8);
            passed &= reg_matches(3, 10);
            passed &= reg_matches(4, 10);
            passed &= reg_matches(5, 10);
         end
         "mx-bypass-rs1-alu": begin
            passed &= reg_matches(1, 10);
            passed &= reg_matches(2, 30);
         end
         "mx-bypass-rs2-alu", "wx-bypass-rs2-alu": begin
            passed &= reg_matches(1, 10);
            passed &= reg_matches(3, 10);
         end
         "wd-stall": begin
            passed &= reg_matches(1, 10);
            passed &= reg_matches(2, 20);
            passed &= reg_matches(3, 50);
         end
         "wx-bypass-rs1-alu": begin
            passed &= reg_matches(1, 10);
            passed &= reg_matches(2, 20);
            passed &= reg_matches(3, 40);
         end
         "mx-bypass-rs1-brcomp", "mx-bypass-rs2-brcomp",
         "wx-bypass-rs1-brcomp", "wx-bypass-rs2-brcomp": begin
            // The branch must not be taken: both following writes retire.
            passed &= reg_matches(3, 30);
            passed &= reg_matches(4, 40);
         end
         default: begin
            $display("No expected result defined for legacy test %s", legacy_test_name);
            passed = 0;
         end
      endcase
      return passed;
   endfunction

   // Borrowed from clockgen.sv
   integer counter = 0;
   always_ff @(posedge clk) begin
      counter <= counter + 1;
      if (counter < `RESET_CYCLES) begin
         rst <= 1;
      end else begin
         rst <= 0;
      end
      if (counter >= `TIMEOUT) begin
         $display("========== Simulation TIMEOUT!!! ==========");
         $finish;
      end
   end

   int total_cycles = 0;
   int insn_exe = 0;
   int stalls = 0;
   int squashes = 0;
   real cpi = 0.0;

   `ifdef HAS_STALL_SIGNAL
      `define GET_STALL (hut.stall)
   `else
      `define GET_STALL (0)
   `endif  
   `ifdef HAS_FLUSH_SIGNAL
      `define GET_FLUSH (hut.flush)
   `else
      `define GET_FLUSH (0)
   `endif

initial begin
      $dumpfile("top_tb.vcd");
      $dumpvars(0, top_tb);
      $system("date");
      wait (!rst);
      forever begin
         @(posedge clk);

         total_cycles++;
         if (hut.flush) begin
            squashes++;
         end
         else if (hut.stall) begin
            stalls++;
         end
         if (hut.wb_wb1.pc_i != '0) begin
            insn_exe++;
         end
      end
   end

   function automatic void print_metrics();

      // Calculate CPI after cycle sync
      if ((total_cycles - stalls - squashes) > 0) begin
         cpi = real'(total_cycles) / real'(insn_exe);
      end else begin
         cpi = 0.0;
      end

      $display("\n===========================================");
      $display("       PIPELINE PERFORMANCE METRICS       ");
      $display("===========================================");
      $display("Total Cycles : %0d", total_cycles);
      $display("Stalls       : %0d", stalls);
      $display("Squashes     : %0d", squashes);
      $display("Final CPI    : %0.2f", cpi);
      $display("===========================================\n");
   endfunction

endmodule: top_tb

