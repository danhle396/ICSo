module sync_debounce (
  input  logic clk,
  input  logic rst_n,
  input  logic sample,
  input  logic din,
  output logic dout
);

  timeunit 1ns;
  timeprecision 100ps;

  logic       s1, s2;
  logic [2:0] sh;

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      s1   <= 1'b0;
      s2   <= 1'b0;
      sh   <= 3'b000;
      dout <= 1'b0;
    end
    else begin
      s1 <= din;
      s2 <= s1;
      if (sample) begin
        sh <= {sh[1:0], s2};
        if ({sh[1:0], s2} == 3'b111)
          dout <= 1'b1;
        else if ({sh[1:0], s2} == 3'b000)
          dout <= 1'b0;
      end
    end
  end

endmodule
