module strobe_gen #(
  parameter int DIV = 250_000
) (
  input  logic clk,
  input  logic rst_n,
  output wire  strobe
);

  timeunit 1ns;
  timeprecision 100ps;

  localparam int W = (DIV > 1) ? $clog2(DIV) : 1;

  logic [W-1:0] cnt;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)
      cnt <= {W{1'b0}};
    else if (cnt == DIV - 1)
      cnt <= {W{1'b0}};
    else
      cnt <= cnt + 1'b1;
  end

  assign strobe = (DIV == 1) ? 1'b1 : (cnt == DIV - 1);

endmodule
