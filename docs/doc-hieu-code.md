# Đọc hiểu mã NetPolGuard

Đối chiếu mã ngày 02/10/2026. Số dòng dưới đây thuộc file nguồn, không phải dòng trong tài liệu này. Các dòng trống chỉ phân tách đoạn; dấu đóng ngoặc kết thúc biểu thức nhiều dòng. Tài liệu giải thích từng câu lệnh, gộp các dòng của cùng một biểu thức để đọc liền nghĩa.

## 1. Hiểu luồng trước khi đọc dòng

```text
python -m netpolguard diff --tam ... --oam ...
  __main__.py → cli.main()
    load_tam / load_oam → documents.load_document()
    compare(tam, oam)
      validate_oam(oam, tam) → validate_tam(tam)
      _observation() cho từng probe
      tổng hợp từng relation → tổng hợp toàn báo cáo
    render_markdown() hoặc json.dumps()
    trả exit code
```

TAM = “cần đúng điều gì”; OAM = “dữ liệu quan sát nói gì”; comparator = “hai bên có khớp không”. Mã hiện tại đọc file, chưa tự tạo Pod hoặc socket. `plan` trong OAM là dữ liệu nhận vào, không phải bằng chứng đã có Probe Planner.

Ba cấp dữ liệu cần phân biệt: relation là kết nối logic; probe là phép thử cụ thể cho nguồn/đích; attempt là một lần thử của probe. Một relation có thể có nhiều probe, mỗi probe có nhiều attempt.

## 2. Cú pháp Python dùng trong dự án

| Cú pháp | Ý nghĩa ở đây |
|---|---|
| dict, ví dụ r['id'] | Bảng key/value; lấy giá trị theo khóa |
| list, ví dụ attempts | Danh sách giữ các phần tử và thứ tự |
| set | Tập giá trị không trùng; dùng dò duplicate hoặc các loại outcome |
| tuple | Nhóm giá trị cố định, dùng làm khóa định danh kết nối |
| enumerate(xs) | Lặp đồng thời chỉ số i và phần tử |
| comprehension | Viết ngắn vòng lặp để tạo list/dict/set |
| lambda r: r['id'] | Hàm ngắn lấy khóa sắp xếp |
| x if condition else y | Biểu thức chọn một trong hai giá trị |
| not issues | True khi danh sách lỗi rỗng |
| all(...) | True nếu mọi phần tử đúng; tập rỗng cũng True nên code kiểm tra có probe riêng |
| **mapping | Trải các cặp key/value vào dict đang tạo |
| try/except | Bắt lỗi dự kiến và chuyển thành kết quả có cấu trúc |
| raise ... from exc | Ném lỗi mới, giữ nguyên nguyên nhân ban đầu |
| with | Quản lý tài nguyên: đóng file hoặc dọn thư mục tạm khi kết thúc |
| _ ở đầu tên | Quy ước hàm nội bộ, không phải kiểm soát truy cập bắt buộc |
| -> int, list[Issue] | Gợi ý kiểu; tự nó không kiểm tra dữ liệu lúc chạy |

## 3. Điểm vào và giao diện dòng lệnh

[__main__.py](D:/STUDY/KLTN/src/netpolguard/__main__.py): dòng 1 nhập main; dòng 3 gọi main rồi dùng SystemExit đưa số trả về thành mã thoát tiến trình. Chỉ `return 1` trong một hàm không tự làm tiến trình thất bại; SystemExit thực hiện bước đó.

[cli.py](D:/STUDY/KLTN/src/netpolguard/cli.py):

| Dòng | Giải thích |
|---|---|
| 1 | Docstring xác định đây là CLI offline |
| 3 | argparse phân tích tham số dòng lệnh |
| 4 | json tạo báo cáo JSON |
| 6 | Nhập kiểu lỗi, hàm đọc và kiểm tra TAM |
| 7 | Nhập đọc OAM, tính hash TAM, kiểm tra OAM |
| 8 | Nhập hàm so sánh và xuất Markdown |
| 11 | Hàm main nhận argv; None nghĩa là argparse đọc tham số tiến trình |
| 12 | Tạo parser, tên hiển thị netpolguard |
| 13 | Bắt buộc chọn subcommand, lưu tên vào args.command |
| 14–15 | Khai báo validate-tam và một đối số đường dẫn |
| 16–17 | Khai báo tam-digest và đường dẫn TAM |
| 18–19 | Tạo hai subcommand validate-oam và diff |
| 20 | Bắt buộc cung cấp --tam |
| 21 | Bắt buộc cung cấp --oam |
| 22–23 | Chỉ diff có --format; cho chọn json/markdown, mặc định json |
| 24 | Parse argv thành args; sai cú pháp lệnh được argparse xử lý riêng |
| 25 | Bắt đầu vùng bắt lỗi đọc tài liệu |
| 26–27 | Lệnh cần hai file thì đọc cả TAM và OAM |
| 28–29 | Với diff, gọi compare; hàm này tự validate trước khi so sánh |
| 30 | In Markdown hoặc JSON thụt 2 dấu cách, sắp key ổn định |
| 31 | Trả mã báo cáo ngay, không chạy phần cuối hàm |
| 32 | Nếu là validate-oam thì lấy danh sách lỗi, không chạy so sánh |
| 33–35 | Với lệnh chỉ cần TAM: đọc rồi validate TAM |
| 36–38 | Nếu yêu cầu hash và TAM hợp lệ: in hash, trả 0 |
| 39–40 | Lỗi đọc/parse được chuyển thành Issue input.read |
| 41–44 | Nếu diff đến đây do lỗi đọc file, in báo cáo invalid và trả 2 |
| 45–49 | Các lệnh validation tạo báo cáo valid, phạm vi kiểm tra và danh sách lỗi |
| 50 | In báo cáo JSON; ensure_ascii=True biểu diễn Unicode bằng escape hợp lệ |
| 51 | Có lỗi trả 2, không lỗi trả 0 |

Các `__init__.py` trong tam/oam/diff đưa hàm từ file implementation ra giao diện package. `__all__` liệt kê tên export; không thực hiện thăm dò mạng.

## 4. Đọc JSON/YAML an toàn và rõ nghĩa

[documents.py](D:/STUDY/KLTN/src/netpolguard/documents.py):

| Dòng | Giải thích |
|---|---|
| 1–5 | Mô tả module; nhập JSON, toán học, đường dẫn và YAML |
| 7 | Giới hạn mỗi file 1 MiB = 1.048.576 byte |
| 9–10 | Kiểu lỗi riêng kế thừa ValueError |
| 12–13 | Hàm dựng mapping không cho key trùng; bắt đầu dict rỗng |
| 14 | Duyệt từng cặp key/value trước khi mất thông tin duplicate |
| 15–16 | Key không phải chuỗi thì từ chối |
| 17–18 | Key đã xuất hiện thì báo duplicate; !r dùng dạng repr trong thông báo |
| 19–20 | Lưu cặp hợp lệ và trả dict |
| 23 | Tạo loader dựa trên SafeLoader |
| 24–26 | Chặn YAML alias trước khi dựng node |
| 27 | Node bình thường chuyển cho phương thức lớp cha |
| 29–33 | Dựng từng key/value YAML rồi đưa qua _unique_pairs, giữ cùng quy tắc với JSON |
| 36–37 | Kiểm tra giá trị Python có thể biểu diễn bằng JSON |
| 38–39 | Giới hạn độ sâu 64, tránh lồng vô hạn hoặc quá sâu |
| 40–41 | Chấp nhận None, chuỗi, bool và int |
| 42–43 | Chấp nhận float hữu hạn, không nhận NaN/Infinity |
| 44–47 | Với list: kiểm tra đệ quy từng phần tử, tăng depth |
| 48–51 | Với dict có key chuỗi: kiểm tra từng value |
| 52 | Kiểu khác như date/set từ YAML bị từ chối |
| 55–57 | Hàm đọc nhận str hoặc Path, chuẩn hóa thành Path |
| 58–59 | Chỉ nhận đuôi json/yaml/yml, không phân biệt hoa thường |
| 60–62 | Mở binary và đọc tối đa giới hạn cộng 1 byte để phát hiện vượt dung lượng |
| 63–64 | Có hơn 1 MiB thì báo lỗi |
| 65 | Giải mã UTF-8, chấp nhận BOM đầu file |
| 66–67 | JSON dùng hook bắt duplicate key |
| 68–69 | YAML dùng loader đã siết quy tắc |
| 70–71 | Kiểm tra kiểu giá trị rồi trả object đã parse |
| 72–73 | Gom lỗi file, giá trị, YAML và recursion về DocumentInputError; giữ nguyên nguyên nhân |

Ví dụ hai dòng `expected: allow` và `expected: deny` trong cùng mapping sẽ bị từ chối khi đọc, thay vì âm thầm giữ dòng cuối.

## 5. Kiểm tra TAM

[tam/validation.py](D:/STUDY/KLTN/src/netpolguard/tam/validation.py):

| Dòng | Giải thích |
|---|---|
| 1–8 | Nhập dataclass, đọc tài nguyên package, JSON, regex và validator JSON Schema |
| 11 | Đặt bí danh load_document → load_tam và DocumentInputError → TamInputError; không viết hai parser khác nhau |
| 12 | Đọc schema đi kèm package, nên vẫn hoạt động khi cài package |
| 13 | Tạo validator theo JSON Schema Draft 2020-12 |
| 14–15 | Regex tên label và thành phần DNS; \Z neo cuối chuỗi |
| 18–22 | Issue có path/code/message; frozen tránh sửa thuộc tính, order cho phép sắp xếp |
| 24–25 | Chuyển Issue thành dict để xuất JSON |
| 28–29 | Tạo JSON Pointer; escape ~ trước / để đường dẫn lỗi không bị hiểu nhầm |
| 32–35 | Tách label key theo /; nhiều hơn một dấu / là không hợp lệ |
| 36–38 | Kiểm tra tên sau dấu / dài tối đa 63 và đúng ký tự |
| 39–43 | Nếu có prefix: kiểm tra tổng độ dài và từng thành phần DNS ngăn bằng dấu chấm |
| 44 | Không có prefix và tên hợp lệ thì True |
| 47–52 | Hàm trả danh sách lỗi; không xác minh nghiệp vụ hay truy vấn cluster |
| 53–56 | Kiểm tra dữ liệu JSON-compatible kể cả caller truyền object trực tiếp |
| 57–60 | Chuyển từng lỗi schema thành Issue, lưu vị trí và loại ràng buộc |
| 61–62 | Cấu trúc sai thì trả ngay, tránh truy cập field không tồn tại |
| 64–65 | Tạo tập ID và bảng danh tính workload đã gặp |
| 66–68 | Duyệt workload, dựng đường dẫn lỗi và lấy ID |
| 69–71 | Phát hiện ID lặp, rồi ghi ID vào tập |
| 72 | Danh tính workload là namespace/kind/name |
| 73–76 | Hai ID khác nhau nhưng cùng danh tính vẫn bị phát hiện |
| 77–79 | Kiểm tra từng label key và ghi lỗi tại đúng key |
| 81–82 | Tạo tập ID quan hệ và bảng kết nối đã gặp |
| 83–85 | Duyệt từng relation, lấy vị trí và ID |
| 86–88 | Phát hiện relation ID trùng |
| 89–91 | source/destination phải tồn tại trong registry workloads |
| 92 | Khóa cạnh có hướng gồm source, destination, port, protocol |
| 93–96 | Cạnh trùng: cùng expected là duplicate, khác expected là conflict |
| 97–98 | Cạnh mới được ghi lại để đối chiếu các cạnh sau |
| 99 | Trả lỗi đã sắp xếp, đầu ra ổn định |

Schema xử lý required/type/enum/giới hạn/field lạ; Python bổ sung tham chiếu và quan hệ giữa nhiều phần tử. Một TAM hợp lệ vẫn có thể mô tả sai nhu cầu nghiệp vụ.

## 6. Kiểm tra OAM và gắn đúng TAM

[oam/validation.py](D:/STUDY/KLTN/src/netpolguard/oam/validation.py):

| Dòng | Giải thích |
|---|---|
| 1–10 | Nhập xử lý thời gian/hash/IP/JSON/schema, parser chung và TAM validator |
| 13–14 | Đọc OAM schema; FormatChecker bật kiểm tra format như timestamp |
| 17–20 | Serialize TAM với key đã sort và không khoảng trắng; hash UTF-8 bằng SHA-256, xuất 64 ký tự hex |
| 23–24 | Đổi Z/z thành UTC +00:00 rồi parse datetime |
| 27–30 | Validate TAM trước; nếu sai thêm /tam vào path để biết lỗi thuộc TAM |
| 31–34 | Từ chối OAM chứa giá trị không tương thích JSON |
| 35–38 | Validate cấu trúc OAM, chuyển lỗi thành Issue và trả sớm nếu sai |
| 39–40 | So tamSha256 với hash TAM hiện tại; khác thì không dùng OAM để kết luận |
| 41–42 | Tạo dict tra cứu relation/workload theo ID |
| 43 | probes để tra ID; identities để phát hiện phép thử trùng |
| 44–48 | Duyệt plan, phát hiện probe ID trùng, lập bảng tra |
| 49–51 | relationId phải trỏ tới relation có thật trong TAM |
| 52–55 | Nếu relation có thật, port/protocol phải giống TAM |
| 56–58 | Namespace nguồn/đích phải đúng workload được tham chiếu |
| 59–63 | Kiểm tra chuỗi IP hợp lệ; không kiểm tra IP đó đang tồn tại trên cluster |
| 64–67 | Nhận diện phép thử bằng relationId, UID nguồn/đích, port/protocol; chặn trùng target |
| 69 | Tập các số lần thử đã gặp |
| 70–74 | Mỗi attempt phải tham chiếu một probe trong plan |
| 75–78 | Cặp probeId/number không được trùng |
| 79–80 | Không cho number vượt số lần thử đã cấu hình |
| 81–85 | Kiểm tra thời gian kết thúc không trước bắt đầu; ngày không hợp lệ thành lỗi |
| 86–88 | connected chỉ dành cho TCP; response chỉ dành cho UDP |
| 89 | Trả danh sách lỗi ổn định |

Hash giúp phát hiện ghép nhầm TAM, không xác thực người tạo OAM. Thứ tự key không ảnh hưởng hash nhưng thứ tự phần tử list vẫn ảnh hưởng. Label được lưu nhưng validator chưa chứng minh probe có danh tính mạng tương đương workload thật.

## 7. Bộ phân loại là phần cần hiểu kỹ nhất

[diff/comparison.py](D:/STUDY/KLTN/src/netpolguard/diff/comparison.py):

| Dòng | Giải thích |
|---|---|
| 1 | Counter đếm phân loại; defaultdict(list) tự tạo list rỗng khi truy cập key mới |
| 3 | Nhập validator OAM, vốn cũng validate TAM |
| 6 | _observation tổng hợp các attempt của một probe |
| 7–8 | Số attempt không đủ/không khớp config → indeterminate |
| 9–10 | Tập outcome đã chuẩn hóa; duyệt từng attempt |
| 11–12 | Bất kỳ check nào False → mẫu không đủ điều kiện |
| 13–14 | connected TCP hoặc response UDP → allow |
| 15–16 | Timeout TCP với checks đã đạt → deny theo quy ước của code hiện tại |
| 17–18 | refused/error hoặc UDP timeout → indeterminate |
| 19–20 | Tập chỉ chứa allow → quan sát allow ổn định |
| 21–22 | Tập chỉ chứa deny → quan sát deny có điều kiện |
| 23 | Kết quả mixed hoặc không đủ điều kiện → indeterminate |
| 26–30 | compare validate trước; lỗi đầu vào → invalid, exit 2 |
| 31–33 | Gom attempts theo probeId |
| 34–36 | Gom probes theo relationId |
| 37 | Danh sách kết quả quan hệ |
| 38 | Duyệt toàn bộ TAM theo ID, kể cả relation không có probe |
| 39–41 | Duyệt probes của relation và chuẩn hóa từng probe |
| 42–44 | Giữ danh tính, kết quả, lý do và các attempt sắp theo number |
| 45 | Lấy tập quan sát của tất cả probe trong relation |
| 46 | Tính kết quả trái kỳ vọng: expected allow thì opposite deny, và ngược lại |
| 47–48 | Có một probe trái kỳ vọng rõ ràng → under/over; ưu tiên drift kể cả probe khác thiếu dữ liệu |
| 49–50 | Không có probe → untested |
| 51–52 | Chưa có drift nhưng còn indeterminate → inconclusive |
| 53–54 | Còn lại → match |
| 55–58 | Lưu thông tin relation và chi tiết probe vào kết quả |
| 59 | Đếm mỗi loại classification |
| 60 | Tổng số quan hệ under và over |
| 61 | Tổng số quan hệ untested và inconclusive |
| 62 | Có drift → 1; không drift nhưng thiếu → 3; còn lại → 0 |
| 63 | Đếm quan hệ có probe và mọi probe đủ quan sát; drift vẫn có thể fully observed |
| 64–66 | Metadata báo cáo, phạm vi declared-plan-offline |
| 67–70 | Tổng quan hệ, coverage, số probe/attempt và count mỗi classification; Counter trả 0 cho loại chưa xuất hiện |
| 71 | Đính kèm toàn bộ kết quả relation |
| 74–77 | Hàm xuất Markdown, escape ký tự có thể phá bảng/HTML và bỏ xuống dòng trong ô |
| 78 | Tạo tiêu đề và trạng thái |
| 79–81 | Nếu có issues, xuất bảng lỗi path/code/message |
| 82–85 | Nếu hợp lệ, xuất coverage và đầu bảng relation |
| 86 | Tạo dòng cho từng relation |
| 87 | Nhắc phạm vi chưa đo/chưa kết luận không phải thành công |
| 88 | Ghép các dòng bằng newline, thêm newline cuối |

**Hai cấp tổng hợp khác nhau:** mixed attempts trong cùng probe → indeterminate. Nhưng một probe deny rõ ràng và một probe khác thiếu dữ liệu trong cùng relation expected allow → under-permission vẫn được giữ. Không được nói code hiện tại “một connected bất kỳ luôn phát hiện over”: quy tắc mixed của cùng probe chưa làm như vậy. Đây là điểm cần thống nhất với tài liệu producer của Việt.

**Coverage không phải accuracy:** 2/2 chỉ nghĩa hai quan hệ có đủ quan sát theo plan cung cấp. Nó không chứng minh plan có mọi endpoint ngoài cluster, và không nói dự đoán đúng ground truth.

## 8. Giải thích từng dòng script demo

[demo-offline.py](D:/STUDY/KLTN/docs/demo-offline.py):

| Dòng | Giải thích |
|---|---|
| 1 | Công bố dữ liệu tổng hợp, không truy cập cluster |
| 2 | deepcopy sao chép cả list/dict lồng nhau, tránh sửa mẫu gốc |
| 3 | JSON để đọc/ghi OAM |
| 4 | Path thao tác đường dẫn |
| 5 | tempfile tạo thư mục dùng tạm |
| 7 | Nhập đúng CLI main đang dùng, không viết lại comparator |
| 9 | __file__ là vị trí script; parents[1] từ docs/demo-offline.py đi lên root dự án |
| 10 | Đường dẫn TAM dùng chung bốn ca |
| 11 | Đọc mẫu OAM gốc thành dict |
| 12 | Ca match là bản sao mẫu, mong đợi mã 0 |
| 13 | Tạo bản sao riêng cho ca drift |
| 14 | Duyệt mọi attempt của bản sao drift |
| 15 | probe-1 đổi tất cả lần thử thành timeout; probe còn lại thành connected |
| 16 | Ghi lý do rõ đây là outcome tổng hợp |
| 17 | Đưa ca drift vào danh sách, mong đợi 1 |
| 18 | Tạo bản sao cho ca thiếu dữ liệu |
| 19 | pop(0) xóa attempt đầu tiên, không xóa TAM hay plan |
| 20 | Ca thiếu attempt mong đợi 3 |
| 21 | Bản sao cho ca invalid |
| 22 | Thay hash bằng chuỗi 64 số 0: đúng dạng hash nhưng sai nội dung TAM |
| 23 | Mong đợi mã 2 |
| 25 | In cảnh báo phạm vi demo |
| 26 | Tạo thư mục tạm; tự dọn khi ra khỏi with |
| 27 | Lần lượt lấy tên ca, OAM và mã mong đợi |
| 28 | Đặt đường dẫn file riêng cho từng ca |
| 29 | Serialize OAM và ghi UTF-8 |
| 30 | In tên ca |
| 31 | Gọi main với tham số giống terminal; lấy mã trả về vào actual |
| 32 | In mã thực tế và mong đợi |
| 33–34 | Nếu khác kỳ vọng, script dừng với thông báo lỗi; nếu mọi ca đúng thì kết thúc bình thường |

## 9. Cách đọc schema và tests

Hai schema nằm cạnh validation.py tương ứng. `type` quy định kiểu; `required` là field bắt buộc; `properties` là ràng buộc từng field; `additionalProperties: false` chặn field lạ; `enum` liệt kê giá trị; `const` khóa giá trị; `items` mô tả phần tử list; `$ref` tái sử dụng định nghĩa; `minimum/maximum`, `minItems`, `pattern` giới hạn dữ liệu. Đọc cùng file ví dụ để biết mỗi field đi qua ràng buộc nào.

Trong tests/test_oam_diff.py, setUp đọc mẫu mới trước mỗi test; outcomes sửa outcome theo probeId; report gọi compare; assertEqual kiểm tra giá trị mong đợi. Test under_and_over_permission đổi hai nhóm attempt giống demo. Test mixed_attempts_are_not_majority_vote chỉ đổi một attempt để kiểm tra mixed. Test missing_relation... xóa plan và samples để chứng minh không âm thầm pass. Test known_drift... chứng minh drift ở probe rõ ràng không bị probe khác thiếu dữ liệu che đi.

Đọc tests/test_tam.py để thấy đầu vào bị từ chối: key trùng, YAML alias, JSON NaN, file quá lớn, tham chiếu không tồn tại, workload trùng và relation mâu thuẫn. Test không chỉ kiểm tra “chương trình không crash” mà còn kiểm tra mã lỗi và tính ổn định đầu ra.

## 10. Tự diễn giải một ca từ đầu tới cuối

Với frontend-to-database expected allow, demo đổi toàn bộ probe-1 thành timeout. Validator thấy cấu trúc/hash/tham chiếu vẫn hợp lệ. _observation thấy đủ attempt, checks True, TCP timeout nên trả deny. compare tính opposite=deny, thấy opposite trong observed nên gán under-permission. Counter đếm drift>0, báo cáo trả exitCode=1. CLI in kết quả và trả 1.

Đây là suy luận trên dữ liệu đưa vào. Những checks True trong fixture không chứng minh cluster thật đã Ready hay policy đã hội tụ. Khi tích hợp, producer phải cung cấp bằng chứng đúng; comparator offline không tự xác minh được điều đó.
