
module traffic_top #(
  parameter int         TICK_DIV = 50_000_000,
  parameter int         FAST_DIV = 5_000_000,
  parameter int         DB_DIV   = 250_000,
  parameter logic [7:0] T_G      = 8'd10,
  parameter logic [7:0] T_G_MAX  = 8'd15,
  parameter logic [7:0] T_Y      = 8'd3,
  parameter logic [7:0] T_R      = 8'd1,
  parameter logic [7:0] T_WALK   = 8'd5,
  parameter logic [7:0] T_RC     = 8'd2
) (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       fast,
  input  logic       ped_btn,
  input  logic       emg_sensor,
  input  logic       car_ns,
  input  logic       car_ew,
  output wire  [2:0] light_ns,
  output wire  [2:0] light_ew,
  output wire        ped_lamp,
  output wire  [7:0] time_left,
  output wire        emergency_active,
  output wire  [3:0] state_dbg,
  output wire        ped_req_dbg,
  output wire        tick_dbg
);

  timeunit 1ns;
  timeprecision 100ps;

  wire       sample;
  wire       emg_sync, ped_clean, car_ns_c, car_ew_c, fast_sync;
  wire       tick, load, hold, last;
  wire [7:0] load_val, cnt;
  logic      ped_q;

  strobe_gen #(.DIV(DB_DIV)) u_strobe (
    .clk    (clk),
    .rst_n  (rst_n),
    .strobe (sample)
  );

  sync_debounce u_db_emg  (.clk(clk), .rst_n(rst_n), .sample(sample), .din(emg_sensor), .dout(emg_sync));
  sync_debounce u_db_ped  (.clk(clk), .rst_n(rst_n), .sample(sample), .din(ped_btn),    .dout(ped_clean));
  sync_debounce u_db_cns  (.clk(clk), .rst_n(rst_n), .sample(sample), .din(car_ns),     .dout(car_ns_c));
  sync_debounce u_db_cew  (.clk(clk), .rst_n(rst_n), .sample(sample), .din(car_ew),     .dout(car_ew_c));
  sync_debounce u_db_fast (.clk(clk), .rst_n(rst_n), .sample(sample), .din(fast),       .dout(fast_sync));

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n)
      ped_q <= 1'b0;
    else
      ped_q <= ped_clean;
  end

  clk_divider #(.TICK_DIV(TICK_DIV), .FAST_DIV(FAST_DIV)) u_div (
    .clk     (clk),
    .rst_n   (rst_n),
    .fast    (fast_sync),
    .restart (load),
    .tick    (tick)
  );

  traffic_fsm #(
    .T_G(T_G), .T_G_MAX(T_G_MAX), .T_Y(T_Y), .T_R(T_R), .T_WALK(T_WALK), .T_RC(T_RC)
  ) u_fsm (
    .clk              (clk),
    .rst_n            (rst_n),
    .tick             (tick),
    .last             (last),
    .emg              (emg_sync),
    .ped_pulse        (ped_clean & ~ped_q),
    .car_ns           (car_ns_c),
    .car_ew           (car_ew_c),
    .load             (load),
    .load_val         (load_val),
    .hold             (hold),
    .light_ns         (light_ns),
    .light_ew         (light_ew),
    .ped_lamp         (ped_lamp),
    .emergency_active (emergency_active),
    .ped_req          (ped_req_dbg),
    .state_dbg        (state_dbg)
  );

  state_timer #(.RESET_VAL(T_G)) u_timer (
    .clk      (clk),
    .rst_n    (rst_n),
    .tick     (tick),
    .load     (load),
    .load_val (load_val),
    .hold     (hold),
    .cnt      (cnt),
    .last     (last)
  );

  bin2bcd8 u_bcd (
    .bin (cnt),
    .bcd (time_left)
  );

  assign tick_dbg = tick;

endmodule
