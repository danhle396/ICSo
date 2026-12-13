module clk_divider #(
  parameter int TICK_DIV = 50_000_000,
  parameter int FAST_DIV = 5_000_000
) (
  input  logic clk,
  input  logic rst_n,
  input  logic fast,
  input  logic restart,
  output logic tick
);

  timeunit 1ns;
  timeprecision 100ps;

  localparam int W = $clog2(TICK_DIV);

  logic [W-1:0] cnt;
  logic         fast_q;
  logic         clr, at_pre, at_last;

  always_comb begin
    clr     = restart || (fast != fast_q);
    at_pre  = fast ? (cnt == FAST_DIV - 2) : (cnt == TICK_DIV - 2);
    at_last = fast ? (cnt == FAST_DIV - 1) : (cnt == TICK_DIV - 1);
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      cnt    <= {W{1'b0}};
      fast_q <= 1'b0;
      tick   <= 1'b0;
    end
    else begin
      fast_q <= fast;
      tick   <= !clr && at_pre;
      if (clr || at_last)
        cnt <= {W{1'b0}};
      else
        cnt <= cnt + 1'b1;
    end
  end

endmodule
