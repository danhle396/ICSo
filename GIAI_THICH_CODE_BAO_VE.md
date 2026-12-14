# Vì sao viết dòng code này? (ôn bảo vệ Project 23)

Số dòng khớp với file hiện tại trong `rtl/` và `quartus/de2_top.sv`.

## Cách trả lời một dòng bất kỳ

Nói đủ 3 ý, theo thứ tự:

1. **Làm gì:** dòng này tạo ra phần cứng gì (FF, mux, bộ so sánh, dây nối).
2. **Vì sao:** yêu cầu nào của đề buộc phải có.
3. **Bỏ đi thì sao:** lỗi cụ thể sẽ xảy ra.

Ví dụ với `state_timer.sv` dòng 22: *"Đây là điều kiện cho phép bộ đếm lùi. Em chỉ giảm khi có tick để đếm theo giây. Có `cnt != 0` vì trạng thái khẩn cấp nạp 0, nếu không chặn thì bộ đếm tràn thành 255."*

---

## Dòng lặp lại ở nhiều file

| Code | Vì sao |
|---|---|
| `module ... #(parameter ...)` | Đổi thời gian, hệ số chia mà không sửa logic; mô phỏng dùng số nhỏ cho nhanh |
| `timeunit 1ns; timeprecision 100ps;` | Đơn vị và độ mịn thời gian cho mô phỏng, không sinh phần cứng |
| `always_ff @(posedge clk or negedge rst_n)` | Sinh flip-flop, reset bất đồng bộ tích cực thấp |
| `if (!rst_n)` | Đưa mạch về trạng thái biết trước |
| `<=` trong `always_ff` | Mọi FF cập nhật đồng thời tại cạnh clock |
| `=` trong `always_comb` | Tính tuần tự từ trên xuống như mạch tổ hợp |
| `{W{1'b0}}` | Số 0 rộng W bit; không dùng `'0` vì Icarus 0.9.7 không hiểu |
| `wire` cho dây nối module và `assign` | Bộ chuyển đổi cho Icarus 0.9.7 đổi `logic` thành `reg`, mà `reg` không nối được ra từ instance |

---

## 1. `strobe_gen.sv`: tạo xung lấy mẫu 5 ms

| Dòng | Code | Vì sao |
|---|---|---|
| 2 | `DIV = 250_000` | 250 000 / 50 MHz = 5 ms |
| 6 | `output wire strobe` | Được gán bằng `assign` |
| 12 | `W = (DIV>1) ? $clog2(DIV) : 1` | Đủ bit để đếm 0..DIV−1; `$clog2(1)=0` sẽ thành vector sai nên ép tối thiểu 1 |
| 14 | `logic [W-1:0] cnt` | Bộ đếm 18 bit |
| 19–20 | `cnt == DIV-1` → 0 | Đếm đúng DIV chu kỳ rồi quay vòng |
| 22 | `cnt + 1'b1` | Đếm lên |
| 25 | `(DIV==1) ? 1'b1 : (cnt==DIV-1)` | Xung rộng đúng 1 chu kỳ. `DIV=1` dùng khi mô phỏng. Viết `assign` vì nếu dùng `always_comb`, sau khi chuyển đổi khối hằng không bao giờ chạy và ra X |

**Thầy hỏi:** *sao không tạo clock 200 Hz?* Vì đó là clock sinh từ logic, gây skew. Em dùng xung enable, cả mạch chỉ một clock.

## 2. `sync_debounce.sv`: đồng bộ và chống dội

| Dòng | Code | Vì sao |
|---|---|---|
| 4 | `input sample` | Xung 5 ms dùng chung cho cả 5 bộ lọc, tiết kiệm bộ đếm |
| 12 | `s1, s2` | 2 FF đồng bộ, giảm rủi ro metastability |
| 13 | `[2:0] sh` | Lưu 3 mẫu gần nhất |
| 17–20 | reset về 0 | Coi như chưa bấm gì |
| 23–24 | `s1 <= din; s2 <= s1;` | Chạy **mỗi clock**, không phụ thuộc `sample`. Chỉ `s2` được dùng tiếp |
| 25 | `if (sample)` | Chỉ lấy mẫu mỗi 5 ms để bỏ qua dội phím |
| 26 | `sh <= {sh[1:0], s2}` | Thanh ghi dịch: bỏ mẫu cũ nhất, thêm mẫu mới |
| 27–28 | `{sh[1:0],s2} == 3'b111` | So trên giá trị **mới**; nếu so `sh` sẽ trễ thêm một mẫu |
| 29–30 | `== 3'b000` | Muốn về 0 cũng cần 3 mẫu |
| (không có `else`) | | 3 mẫu khác nhau thì giữ `dout`. Đây là FF nên giữ giá trị là đúng, không phải latch |

**Thầy hỏi:** *lọc được xung bao lâu?* Ngắn hơn 10 ms bị lọc, từ 15 ms trở lên chắc chắn qua. Ở giữa tuỳ thời điểm lấy mẫu.

## 3. `clk_divider.sv`: tạo tick 1 Hz / 10 Hz

| Dòng | Code | Vì sao |
|---|---|---|
| 2–3 | `TICK_DIV`, `FAST_DIV` | 1 Hz bình thường, 10 Hz để demo |
| 8 | `input restart` | Nối với `load`: mỗi lần đổi pha thì đếm lại từ đầu |
| 15 | `W = $clog2(TICK_DIV)` | 26 bit cho 50 triệu |
| 18 | `fast_q` | Giá trị `fast` chu kỳ trước, để phát hiện gạt công tắc |
| 22 | `clr = restart \|\| (fast != fast_q)` | Gạt sang nhanh khi `cnt` đã vượt 5 triệu thì so sánh bằng không bao giờ đúng cho đến khi tràn. Phải xoá `cnt` |
| 23 | `at_pre = (cnt == DIV-2)` | Báo sớm 1 chu kỳ, vì `tick` còn đi qua một FF |
| 24 | `at_last = (cnt == DIV-1)` | Điểm quay vòng |
| 34 | `fast_q <= fast` | Nhớ giá trị cũ |
| 35 | `tick <= !clr && at_pre` | `tick` ra từ FF: cắt bộ so sánh 26 bit khỏi đường qua FSM, rút ngắn critical path. `!clr` chặn tick thừa |
| 36–39 | xoá hoặc tăng `cnt` | |

**Thầy hỏi ★:** *bỏ `restart` thì sao?* Đèn vàng do khẩn cấp vào lệch nhịp tick, có thể chỉ còn khoảng 2 giây thay vì 3.

**Giới hạn:** cần `DIV >= 2`.

## 4. `state_timer.sv`: đếm lùi thời gian pha

| Dòng | Code | Vì sao |
|---|---|---|
| 2, 19 | `RESET_VAL` | Sau reset ở `NS_G` nên nạp sẵn thời gian xanh |
| 8, 10 | `load_val`, `cnt[7:0]` | 8 bit đủ cho giá trị lớn nhất hiện tại |
| 20–21 | `if (load) cnt <= load_val` | Đổi pha thì nạp ngay, ưu tiên hơn đếm |
| 22 | `tick && !hold && cnt != 0` | Đếm theo giây; `hold` giữ ở 1 khi kéo dài xanh; chặn tràn dưới |
| 23 | `cnt - 8'd1` | Đếm lùi nên hiện được thời gian còn lại |
| 26 | `last = (cnt == 1)` | `tick` khi `cnt=1` kết thúc pha, nên pha dài đúng T tick. So với 0 sẽ dài T+1 |

## 5. `bin2bcd8.sv`: đổi nhị phân sang BCD (double dabble)

| Dòng | Code | Vì sao |
|---|---|---|
| 9 | `[15:0] s` | 8 bit cao chứa hàng chục và đơn vị, 8 bit thấp chứa số đang đổi |
| 10, 14 | `for (i...8)` | Tổng hợp **trải vòng lặp** thành 8 tầng tổ hợp, không chạy theo clock |
| 13 | `s = {8'd0, bin}` | Khởi tạo |
| 15–16 | `>= 5 thì +3` | Trước khi nhân đôi: chữ số ≥5 cộng 3 để phép dịch tự nhớ đúng hệ 10. Ví dụ (5+3)×2 = 16 = `0001_0000` = "10" |
| 17 | `s = s << 1` | Đưa thêm một bit |
| 19 | `bcd = s[15:8]` | Lấy kết quả |

**Thầy hỏi:** *sao không dùng `/10`, `%10`?* Bộ chia tốn LE. Bản thử dùng vòng lặp trừ 10 tốn 159 LE, double dabble 24 LE.

**Giới hạn:** chỉ đúng cho 0..99 (không có hàng trăm).

## 6. `traffic_fsm.sv`: bộ điều khiển

### Khai báo

| Dòng | Code | Vì sao |
|---|---|---|
| 2–7 | `T_G`...`T_RC` | Thời gian từng pha (giây) |
| 31–39 | `localparam` mã trạng thái | Không dùng `enum` vì Icarus 0.9.7 không hỗ trợ; Quartus vẫn nhận ra FSM và mã hoá lại |
| 41–43 | `L_R=100, L_Y=010, L_G=001` | Thứ tự `{R,Y,G}`, mỗi đèn một bit |
| 45 | `EXT_MAX = T_G_MAX - T_G` | Kéo dài tối đa 5 giây |
| 48 | `next_ew` | Nhớ lượt kế tiếp thuộc hướng nào |
| 49 | `[2:0] ext_cnt` | 3 bit đếm được đến 7, đủ cho 5. Nếu đổi tham số làm `EXT_MAX > 7` phải tăng độ rộng |

### Logic chuyển trạng thái

| Dòng | Code | Vì sao |
|---|---|---|
| 53–54 | `next_state = state; extend = 0` | **Gán mặc định để không sinh latch** |
| 55 | `done = tick && last` | Đúng tick cuối của pha |
| 56 | `!ped_req && ext_cnt < EXT_MAX` | Chỉ kéo dài khi không ai chờ và chưa quá 15 giây |
| 57 | `unique case` | Khẳng định các nhánh không chồng nhau, công cụ không cần mạch ưu tiên |
| 59 | `NS_G`: `emg` → `NS_Y` | Xét đầu tiên = ưu tiên cao nhất. Đi qua vàng, không nhảy thẳng sang đỏ |
| 60 | `done && !car_ew && ext_room` → `extend` | Hướng kia không có xe thì ở lại xanh thêm 1 giây |
| 61 | `done` → `NS_Y` | Hết giờ bình thường |
| 62–63 | `NS_Y` chỉ xét `done` | Vàng phải chạy **đủ** 3 giây, kể cả khi khẩn cấp |
| 64–66 | `RED1` | Đang đỏ cả hai nên khẩn cấp vào ngay; hết giờ thì phục vụ đi bộ, không thì sang EW |
| 67–75 | `EW_G, EW_Y, RED2` | Đối xứng với phía NS |
| 76–78 | `PED_WALK` | Xong thì trả lượt theo `next_ew` |
| 79–80 | `EMERGENCY`: `!emg` → `RECOVER` | Không có thời hạn, giữ đỏ đến khi hết khẩn cấp |
| 81–84 | `RECOVER` | 2 giây đỏ an toàn; khẩn cấp lại thì quay về |
| 85 | `default → NS_G` | Trạng thái lạ (nhiễu) thì quay về an toàn |

### Điều khiển timer

| Dòng | Code | Vì sao |
|---|---|---|
| 90 | `load = (next_state != state)` | Chỉ nạp khi thật sự đổi trạng thái; kéo dài xanh không nạp lại |
| 91 | `hold = extend` | Giữ `cnt = 1` thêm một giây |
| 92 | `case (next_state)` | Nạp thời gian của pha **sắp vào**, cùng cạnh clock với `state` |
| 93–97 | chọn `load_val` | |
| 98 | `default: 8'd0` | `EMERGENCY` không đếm; đủ nhánh nên không sinh latch |

### Thanh ghi

| Dòng | Code | Vì sao |
|---|---|---|
| 104–111 | giá trị reset | Bắt đầu ở NS xanh, EW đỏ, đèn khớp với trạng thái |
| 114 | `state <= next_state` | State register |
| 115 | `emergency_active <= emg` | Cờ báo đã nhận yêu cầu, trễ 1 clock |
| 117–120 | `next_ew` | Vào vàng NS → lượt sau là EW, và ngược lại. Nhờ vậy sau khẩn cấp hay đi bộ, hướng vừa bị cắt không chiếm lượt tiếp |
| 122–123 | vào pha xanh → `ext_cnt = 0` | Mỗi lần xanh được kéo dài lại từ đầu |
| 124–125 | `extend` → `ext_cnt + 1` | Đếm số giây đã kéo dài |
| 127–128 | vào `PED_WALK` → xoá `ped_req` | Yêu cầu đã được phục vụ; viết trước nên ưu tiên hơn đặt |
| 129–130 | có `ped_pulse` và không ở `PED_WALK` → đặt | Nhớ lần bấm; bấm trong lúc đang đi bộ thì bỏ qua |
| 132–134 | mặc định đỏ, tắt đèn đi bộ | An toàn: không liệt kê thì là đỏ |
| 135–142 | `case (next_state)` | Đèn ra từ FF nên không glitch, và đổi cùng lúc với `state` |
| 146–158 | giải mã `state_dbg` | Trông thừa, nhưng cần: Quartus mã hoá lại state thành one-hot, khối này đổi về số 0–8 để hiện HEX |

**Thầy hỏi ★:** *Moore hay Mealy?* Đèn là Moore. `load`, `hold` phụ thuộc cả ngõ vào nên mang tính Mealy.

**Thầy hỏi ★:** *sao đèn giải mã từ `next_state` mà vẫn là Moore?* Vì qua FF, sau cạnh clock đèn chỉ tương ứng với `state` hiện tại.

## 7. `traffic_top.sv`: ghép các khối

| Dòng | Code | Vì sao |
|---|---|---|
| 2–10 | tham số | Board dùng số thật, testbench dùng số nhỏ |
| 19–26 | cổng ra `wire` | Lấy trực tiếp từ instance |
| 22–26 | `time_left`, `*_dbg` | Hiển thị và gỡ lỗi trên board |
| 32–36 | khai báo dây | `ped_q` là `logic` vì gán trong `always_ff` |
| 38–42 | `u_strobe` | Một bộ tạo xung cho cả 5 bộ lọc |
| 44–48 | 5 × `sync_debounce` | Mọi ngõ vào ngoài đều phải đồng bộ, kể cả `fast` |
| 50–55 | `ped_q <= ped_clean` | Trễ một chu kỳ để dò cạnh lên |
| 57–63 | `.restart(load)` | Đồng bộ giây với đầu pha |
| 73 | `ped_clean & ~ped_q` | Xung 1 chu kỳ: giữ nút chỉ tính một lần bấm |
| 87 | `.RESET_VAL(T_G)` | Khớp với trạng thái reset của FSM |
| 98–101 | `u_bcd` | Đổi `cnt` để hiện 2 chữ số |
| 103 | `tick_dbg = tick` | Đưa ra cho đèn heartbeat |

## 8. `de2_top.sv`: lớp bọc cho board DE2

| Dòng | Code | Vì sao |
|---|---|---|
| 1–15 | tên cổng `CLOCK_50`, `SW`, `KEY`... | Trùng tên để gán chân; tách phần phụ thuộc board khỏi `traffic_top` |
| 24–29 | `{rst_n, rst_meta}` | Reset tác động ngay, nhả sau 2 cạnh clock: tránh vi phạm recovery/removal. `KEY` nhấn là mức 0 |
| 31–35 | tham số board | 1 Hz, 10 Hz, 5 ms |
| 38–42 | `SW`, `~KEY[1]` | Đảo vì nút tích cực thấp còn lõi cần mức cao. Cảm biến giả lập bằng công tắc |
| 53–58 | `hb <= ~hb` | LED nháy theo tick, chứng tỏ mạch đang chạy |
| 60–74 | `hex7seg` | LED 7 đoạn DE2 **tích cực thấp**, thứ tự `{g,f,e,d,c,b,a}`; `default` hiện dấu `-` |
| 76–83 | `lamp7seg` | Hiện chữ `r`, `y`, `G` |
| 86–87 | `LEDR = 0; LEDG = 0` | Gán mặc định: LED không dùng thì tắt, không để hở bit |
| 88–93 | nối đèn | Đỏ ra LEDR, vàng và xanh ra LEDG (LED xanh lá) vì board không có LED vàng |
| 94–97 | LED phụ | Đi bộ, đang chờ, khẩn cấp, heartbeat |
| 98–102 | HEX0–4 | Thời gian còn lại, đèn hai hướng, số trạng thái |
| 103–105 | `7'h7F` | Tắt HEX không dùng |

---

## Nếu gặp dòng chưa nhớ

Đừng đoán. Nói: *"Dòng này nằm trong khối ..., khối đó làm nhiệm vụ ...; tín hiệu này được dùng ở ..."* rồi lần theo tín hiệu. Thầy thường chấm cách lần mạch hơn là thuộc lòng.

**Tập trước 6 chỗ hay bị xoáy:** `clk_divider` dòng 22 và 35; `sync_debounce` dòng 23–27; `state_timer` dòng 22; `traffic_fsm` dòng 53–54, 90 và 146–158; `de2_top` dòng 24–29.
