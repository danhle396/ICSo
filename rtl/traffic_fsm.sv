module traffic_fsm #(
  parameter logic [7:0] T_G     = 8'd10,
  parameter logic [7:0] T_G_MAX = 8'd15,
  parameter logic [7:0] T_Y     = 8'd3,
  parameter logic [7:0] T_R     = 8'd1,
  parameter logic [7:0] T_WALK  = 8'd5,
  parameter logic [7:0] T_RC    = 8'd2
) (
  input  logic       clk,
  input  logic       rst_n,
  input  logic       tick,
  input  logic       last,
  input  logic       emg,
  input  logic       ped_pulse,
  input  logic       car_ns,
  input  logic       car_ew,
  output logic       load,
  output logic [7:0] load_val,
  output logic       hold,
  output logic [2:0] light_ns,
  output logic [2:0] light_ew,
  output logic       ped_lamp,
  output logic       emergency_active,
  output logic       ped_req,
  output logic [3:0] state_dbg
);

  timeunit 1ns;
  timeprecision 100ps;

  localparam logic [3:0] NS_G      = 4'd0;
  localparam logic [3:0] NS_Y      = 4'd1;
  localparam logic [3:0] RED1      = 4'd2;
  localparam logic [3:0] EW_G      = 4'd3;
  localparam logic [3:0] EW_Y      = 4'd4;
  localparam logic [3:0] RED2      = 4'd5;
  localparam logic [3:0] PED_WALK  = 4'd6;
  localparam logic [3:0] EMERGENCY = 4'd7;
  localparam logic [3:0] RECOVER   = 4'd8;

  localparam logic [2:0] L_R = 3'b100;
  localparam logic [2:0] L_Y = 3'b010;
  localparam logic [2:0] L_G = 3'b001;

  localparam logic [7:0] EXT_MAX = T_G_MAX - T_G;

  logic [3:0] state, next_state;
  logic       next_ew;
  logic [2:0] ext_cnt;
  logic       done, ext_room, extend;

  always_comb begin
    next_state = state;
    extend     = 1'b0;
    done       = tick && last;
    ext_room   = !ped_req && (ext_cnt < EXT_MAX);
    unique case (state)
      NS_G:
        if (emg)                              next_state = NS_Y;
        else if (done && !car_ew && ext_room) extend     = 1'b1;
        else if (done)                        next_state = NS_Y;
      NS_Y:
        if (done)      next_state = emg ? EMERGENCY : RED1;
      RED1:
        if (emg)       next_state = EMERGENCY;
        else if (done) next_state = ped_req ? PED_WALK : EW_G;
      EW_G:
        if (emg)                              next_state = EW_Y;
        else if (done && !car_ns && ext_room) extend     = 1'b1;
        else if (done)                        next_state = EW_Y;
      EW_Y:
        if (done)      next_state = emg ? EMERGENCY : RED2;
      RED2:
        if (emg)       next_state = EMERGENCY;
        else if (done) next_state = ped_req ? PED_WALK : NS_G;
      PED_WALK:
        if (emg)       next_state = EMERGENCY;
        else if (done) next_state = next_ew ? EW_G : NS_G;
      EMERGENCY:
        if (!emg)      next_state = RECOVER;
      RECOVER:
        if (emg)       next_state = EMERGENCY;
        else if (done) next_state = ped_req ? PED_WALK
                                  : next_ew ? EW_G : NS_G;
      default:         next_state = NS_G;
    endcase
  end

  always_comb begin
    load = (next_state != state);
    hold = extend;
    unique case (next_state)
      NS_G, EW_G: load_val = T_G;
      NS_Y, EW_Y: load_val = T_Y;
      RED1, RED2: load_val = T_R;
      PED_WALK:   load_val = T_WALK;
      RECOVER:    load_val = T_RC;
      default:    load_val = 8'd0;
    endcase
  end

  always_ff @(posedge clk or negedge rst_n) begin
    if (!rst_n) begin
      state            <= NS_G;
      next_ew          <= 1'b0;
      ext_cnt          <= 3'd0;
      ped_req          <= 1'b0;
      emergency_active <= 1'b0;
      light_ns         <= L_G;
      light_ew         <= L_R;
      ped_lamp         <= 1'b0;
    end
    else begin
      state            <= next_state;
      emergency_active <= emg;

      if (load && next_state == NS_Y)
        next_ew <= 1'b1;
      else if (load && next_state == EW_Y)
        next_ew <= 1'b0;

      if (load && (next_state == NS_G || next_state == EW_G))
        ext_cnt <= 3'd0;
      else if (extend)
        ext_cnt <= ext_cnt + 3'd1;

      if (load && next_state == PED_WALK)
        ped_req <= 1'b0;
      else if (ped_pulse && state != PED_WALK)
        ped_req <= 1'b1;

      light_ns <= L_R;
      light_ew <= L_R;
      ped_lamp <= 1'b0;
      unique case (next_state)
        NS_G:     light_ns <= L_G;
        NS_Y:     light_ns <= L_Y;
        EW_G:     light_ew <= L_G;
        EW_Y:     light_ew <= L_Y;
        PED_WALK: ped_lamp <= 1'b1;
        default:  ;
      endcase
    end
  end

  always_comb begin
    unique case (state)
      NS_G:      state_dbg = 4'd0;
      NS_Y:      state_dbg = 4'd1;
      RED1:      state_dbg = 4'd2;
      EW_G:      state_dbg = 4'd3;
      EW_Y:      state_dbg = 4'd4;
      RED2:      state_dbg = 4'd5;
      PED_WALK:  state_dbg = 4'd6;
      EMERGENCY: state_dbg = 4'd7;
      RECOVER:   state_dbg = 4'd8;
      default:   state_dbg = 4'hF;
    endcase
  end

endmodule
