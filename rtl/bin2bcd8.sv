module bin2bcd8 (
  input  logic [7:0] bin,
  output logic [7:0] bcd
);

  timeunit 1ns;
  timeprecision 100ps;

  logic [15:0] s;
  int          i;

  always_comb begin
    s = {8'd0, bin};
    for (i = 0; i < 8; i++) begin
      if (s[11:8] >= 4'd5)  s[11:8]  = s[11:8]  + 4'd3;
      if (s[15:12] >= 4'd5) s[15:12] = s[15:12] + 4'd3;
      s = s << 1;
    end
    bcd = s[15:8];
  end

endmodule
