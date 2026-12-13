module traffic_sva #(
  parameter int TICK_DIV = 50_000_000,
  parameter int T_Y      = 3,
  parameter int T_G_MAX  = 15
) (
  input logic       clk,
  input logic       rst_n,
  input logic       fast_sync,
  input logic       emg_sync,
  input logic [2:0] light_ns,
  input logic [2:0] light_ew,
  input logic       ped_lamp,
  input logic       emergency_active
);

  localparam int YLEN = T_Y * TICK_DIV;
  localparam int GMAX = T_G_MAX * TICK_DIV;
  localparam int L    = YLEN + 1;

  default clocking cb @(posedge clk); endclocking

  a_safe: assert property (disable iff (!rst_n)
    !(light_ns[0] && light_ew[0]));

  a_emg: assert property (disable iff (!rst_n)
    $rose(emg_sync) |-> ##[1:3] emergency_active);

  a_yel_ns: assert property (disable iff (!rst_n)
    $fell(light_ns[0]) |-> light_ns[1]);
  a_yel_ew: assert property (disable iff (!rst_n)
    $fell(light_ew[0]) |-> light_ew[1]);

  a_onehot: assert property (disable iff (!rst_n)
    $onehot(light_ns) && $onehot(light_ew));

  a_ped: assert property (disable iff (!rst_n)
    ped_lamp |-> light_ns[2] && light_ew[2]);

  a_allred: assert property (disable iff (!rst_n || fast_sync)
    emg_sync [*L+1] |-> light_ns[2] && light_ew[2] && !ped_lamp);

  a_gmax_ns: assert property (disable iff (!rst_n || fast_sync)
    $rose(light_ns[0]) |-> light_ns[0] [*1:GMAX] ##1 !light_ns[0]);
  a_gmax_ew: assert property (disable iff (!rst_n || fast_sync)
    $rose(light_ew[0]) |-> light_ew[0] [*1:GMAX] ##1 !light_ew[0]);

  a_ylen_ns: assert property (disable iff (!rst_n || fast_sync)
    $rose(light_ns[1]) |-> light_ns[1] [*YLEN] ##1 !light_ns[1]);
  a_ylen_ew: assert property (disable iff (!rst_n || fast_sync)
    $rose(light_ew[1]) |-> light_ew[1] [*YLEN] ##1 !light_ew[1]);

  c_green_cut: cover property (disable iff (!rst_n)
    light_ns[0] ##1 emg_sync ##[1:$] light_ns[1] ##[1:$] (light_ns[2] && light_ew[2]));

endmodule

module traffic_sva_bind;
  bind traffic_top traffic_sva #(
    .TICK_DIV (TICK_DIV),
    .T_Y      (T_Y),
    .T_G_MAX  (T_G_MAX)
  ) u_sva (
    .clk              (clk),
    .rst_n            (rst_n),
    .fast_sync        (fast_sync),
    .emg_sync         (emg_sync),
    .light_ns         (light_ns),
    .light_ew         (light_ew),
    .ped_lamp         (ped_lamp),
    .emergency_active (emergency_active)
  );
endmodule
