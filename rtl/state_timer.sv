module state_timer #(
  parameter logic [7:0] RESET_VAL = 8'd10
) (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       tick,
  input  logic       load,
  input  logic [7:0] load_val,
  input  logic       hold,
  output logic [7:0] cnt,
  output logic       last
);

  timeunit 1ns;
  timeprecision 100ps;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)
      cnt <= RESET_VAL;
    else if (load)
      cnt <= load_val;
    else if (tick && !hold && cnt != 8'd0)
      cnt <= cnt - 8'd1;
  end

  always_comb last = (cnt == 8'd1);

endmodule
