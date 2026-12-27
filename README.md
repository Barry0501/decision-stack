# decision-stack

Kho quyết định phân cấp 5 layer, trong đó layer thấp thắng khi xung đột. Mỗi
quyết định là một file Markdown có front matter YAML, vị trí thư mục là layer,
và CI kiểm tra các quy tắc như kiểm tra code.

Kho chỉ lo cấu trúc spec. Nó không kiểm tra code có làm đúng spec hay không.

| Layer | Thư mục | Tiền tố ID | Nội dung |
| --- | --- | --- | --- |
| L1 | `L1-invariants` | `INV-` | Điều luôn đúng. Không có ngoại lệ |
| L2 | `L2-principles` | `PRN-` | Nguyên tắc kiến trúc |
| L3 | `L3-standards` | `STD-` | Chuẩn dùng chung cho nhiều module |
| L4 | `L4-specs` | `SPEC-` | Quy tắc và hành vi của một module |
| L5 | `L5-local` | `LOC-` | Quyết định cục bộ, gần code nhất |

## Bảy layer nội dung của một spec

Đây là cách chia **nội dung** của một spec theo người đọc. Nó khác với 5 layer
L1–L5 ở trên, vốn chia quyết định theo **độ ưu tiên** khi xung đột. Các công cụ
trong kho không kiểm tra cách chia bảy layer này.

| # | Layer | Nội dung chính | Người đọc chính |
| --- | --- | --- | --- |
| 1 | Context / Business | Mục tiêu, vấn đề, stakeholder, phạm vi (in/out of scope), ràng buộc, KPI | PM, BA, khách hàng |
| 2 | Functional (use case / flow) | Actor, user story, luồng chính, luồng ngoại lệ, acceptance criteria | PM, QA, dev |
| 3 | Domain / Data | Entity, quan hệ, quy tắc nghiệp vụ, state machine, thuật ngữ (glossary) | BA, dev backend, QA |
| 4 | Interface | API contract (request/response, mã lỗi, phân quyền), event, tích hợp bên thứ ba | Frontend, mobile, backend, QA |
| 5 | Presentation (UI/UX) | Màn hình, trạng thái (loading/empty/error), validation, thông báo, i18n | Designer, FE, Flutter dev, QA |
| 6 | Cross-cutting / NFR | Bảo mật, hiệu năng, logging, audit, khả năng mở rộng, tương thích | Dev, DevOps, security |
| 7 | Decision & Traceability | Các quyết định kiến trúc và lý do (ADR), câu hỏi còn mở, ma trận truy vết yêu cầu → màn hình → API → test case | Cả team |

### Tại sao chia như vậy

1. **Tách mối quan tâm (separation of concerns).** Người làm business không cần
   đọc schema DB. Dev không phải lục trong đoạn văn mô tả để tìm mã lỗi.
2. **Mỗi layer thay đổi với tốc độ khác nhau.** Mục tiêu business ít đổi, còn
   UI và API đổi liên tục. Tách ra thì sửa một nơi không kéo theo sửa lan.
3. **Truy vết được.** Mỗi yêu cầu ở layer 2 trỏ xuống data, API, UI và test.
   Khi QA chuyển bug ticket, dev biết ngay bug thuộc layer nào và spec nào đã
   mô tả sai hoặc thiếu.
4. **Phát hiện thiếu sót sớm.** Nếu một use case không có API tương ứng, hoặc
   một API không có màn hình dùng đến, thì spec đang có lỗ hổng.
5. **Làm song song.** FE, BE và QA có thể làm việc từ cùng một nguồn khi layer
   Interface đã chốt, không cần chờ nhau.
6. **Tái sử dụng.** Layer Domain, Interface và Cross-cutting có thể dùng lại
   giữa các module, ví dụ chuẩn lỗi, chuẩn phân quyền, chuẩn đặt tên API.

## Cài vào dự án khác

Kho này cũng là một plugin Claude Code. Cài plugin một lần:

```bash
claude plugin marketplace add Barry0501/decision-stack
```

```bash
claude plugin install decision-stack@decision-stack
```

Sau đó, trong một session Claude Code ở dự án bất kỳ:

| Lệnh | Việc làm |
| --- | --- |
| `/decision-stack:init` | Tạo thư mục `decision-stack/`, workflow, pre-commit và mẫu PR |
| `/decision-stack:save` | Sau khi sửa quyết định: ghi sổ (hỏi xác nhận lý do), sinh lại `generated/`, kiểm tra |
| `/decision-stack:update` | Cập nhật `tools/`, `schemas/`, `requirements*.txt`, mẫu ADR; giữ nguyên dữ liệu |
| `/decision-stack:review-decisions` | Soát quyết định của dự án |
| `/decision-stack:write-spec` | Viết hoặc viết lại spec một feature thành quyết định SPEC, theo template và checklist |

Để nhận phiên bản plugin mới trước khi chạy `update`:

```bash
claude plugin marketplace update decision-stack
```

```bash
claude plugin update decision-stack@decision-stack
```

Không dùng Claude Code thì chạy thẳng script từ một bản clone của kho này (thêm
`--update` để cập nhật):

```bash
python3 scripts/install.py <thư-mục-dự-án>
```

File đã có ở gốc dự án (workflow, `.pre-commit-config.yaml`, mẫu PR) không bị
ghi đè; hãy tự gộp từ `templates/`. `CODEOWNERS` và branch protection phải cấu
hình tay. 
### Đánh số phiên bản

Khi còn ở `0.x`: thêm tính năng, hoặc đổi điều gì có thể làm CI của dự án đang
dùng bị đỏ, thì tăng số giữa (`0.3.0` → `0.4.0`). Sửa lỗi hay sửa chữ thì tăng
số cuối (`0.3.0` → `0.3.1`). Số nằm trong `.claude-plugin/plugin.json`.

- CI chặn PR đổi nội dung được phát hành mà không tăng số
  (`scripts/check_version.py`).
- Sau khi merge vào `main`, workflow `release` tự gắn tag `v<version>`.

## Cấu trúc

```text
decisions/L1-invariants/ ... L5-local/   quyết định, mỗi file một quyết định
waivers/                                 ngoại lệ có thời hạn
ledger/                                  sổ cái thay đổi, chỉ ghi thêm
adr/                                     ADR, bắt buộc khi sửa L1 hoặc L2
schemas/                                 JSON Schema của quyết định và waiver
generated/                               sinh tự động, không sửa tay
decision-stack.yml                       module, lĩnh vực, giới hạn
subjects.yml                             danh mục subject dùng chung, chủ đề nhạy cảm
tools/                                   các công cụ bên dưới
CODEOWNERS                               người duyệt mọi thay đổi trong kho
.claude/commands/review-decisions.md     lệnh soát bằng Claude Code
```

## Công cụ

Cài đặt một lần:

```bash
pip install -r requirements.txt
```

| Lệnh | Việc làm | Chặn merge khi |
| --- | --- | --- |
| `python tools/decisions_validate.py` | Cấu trúc, `depends_on`, waiver, xung đột | Có lỗi |
| `python tools/decisions_generate.py` | Sinh `generated/`; thêm `--check` để chỉ kiểm tra | `generated/` lỗi thời |
| `python tools/decisions_classify.py` | Đối chiếu layer khai báo với rubric và tín hiệu máy đo | Thiếu người xác nhận layer |
| `python tools/decisions_ledger.py record <ID> --reason "..."` | Ghi thêm một mục vào sổ cái | (là lệnh ghi) |
| `python tools/decisions_query.py` | Tra cứu quyết định và rule, xem mục [Tra cứu](#tra-cứu) | Không chặn merge |
| `python tools/decisions_eval.py` | Đo độ chính xác của phân loại layer; thêm `--llm` để đo cả Claude | Không chặn merge |
| `python tools/decisions_process.py --base origin/main` | Quy trình sửa L1, L2 và trạng thái ADR trong một PR | Thiếu ADR, label, hoặc ADR chưa chốt |
| `python -m unittest discover -s tests` | Test của chính các công cụ | Test hỏng |

Mọi công cụ thoát mã 0 khi đạt, 1 khi có lỗi, 2 khi không chạy được, và nhận
`--today YYYY-MM-DD` để thử trước tình huống hết hạn. Trên GitHub Actions lỗi
được in dạng annotation, hiện ngay trên file trong PR.

## Viết một quyết định

```yaml
---
id: STD-DATA-002
title: Sửa đồng thời trên cùng bản ghi
layer: 3
status: accepted
date: 2026-12-23
owners: [Barry0501]
scope: ['*']
rubric:
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-DATA-002.R1
    subject: data.concurrency.stale_write
    modality: MUST
    value: từ chối và yêu cầu tải lại
---
Mô tả bằng văn xuôi, lý do, ví dụ.
```

ID có dạng `<tiền tố>[-<NHÓM>]-<3 chữ số>`, và tên file bắt đầu bằng ID. Chỉ
quyết định `accepted` mới có hiệu lực: rule của `draft` không tham gia xung đột
hay `effective-rules`.

`scope` quyết định rule áp dụng cho module nào. Trong `decision-stack.yml`,
mỗi module khai các lĩnh vực nó có. Rule có scope là một lĩnh vực (ví dụ `api`)
áp dụng cho mọi module có lĩnh vực đó; `"*"` áp dụng cho tất cả.

## Tra cứu

`decisions_query.py` đọc thẳng file quyết định và sổ cái, không cần AI. Trong dự
án đã cài, thêm `decision-stack/` trước đường dẫn.

```bash
python tools/decisions_query.py --module order-payment --modality MUST_NOT
```

| Muốn biết | Tham số |
| --- | --- |
| Rule áp dụng cho một module, rule nào đã bị ghi đè | `--module <tên>` |
| Rule về một chủ đề, kể cả subject con | `--subject orders.payment` |
| Lọc theo layer, loại yêu cầu, trạng thái | `--layer 1 4`, `--modality MUST`, `--status all` |
| Tìm một cụm từ | `--text "giá sàn"` |
| Một quyết định, mô tả và lịch sử | `SPEC-ORD-005` |
| Rule tại một ngày | `--as-of 2026-12-27` |
| Đưa sang công cụ khác | `--json` |

Mặc định chỉ hiện quyết định `accepted`, trừ khi nêu đích danh ID. `--as-of` chỉ
biết từ ngày mở sổ, không áp dụng thứ tự ưu tiên và waiver, và không dùng được
với `--module`, `--text`, `--status`.

Plugin có sẵn skill `query-decisions`, nhắc Claude query trước, không thấy mới
grep, và không coi thứ chỉ có trong code là quy định. Claude tự nạp skill khi câu
hỏi liên quan, nên đây là hướng dẫn chứ không ép buộc được. Muốn chắc hơn trong
một dự án thì nhắc lại quy tắc này trong `CLAUDE.md` của dự án.

## Sổ cái

File trong `decisions/` là bản hiện hành. `ledger/<ID>/NNNN.yml` ghi lại mỗi
lần bản đó đổi: ngày, người, lý do, trạng thái, rule tại thời điểm ghi và mã băm
của file. Bật bằng `ledger: true` trong `decision-stack.yml`.

Sửa xong một quyết định thì ghi sổ rồi sinh lại:

```bash
python tools/decisions_ledger.py record SPEC-ORD-005 --reason "Cho phép thủ quỹ ghi nhận"
```

```bash
python tools/decisions_generate.py
```

`generated/ledger.md` liệt kê các mục theo thời gian và giá trị trước, sau của
từng rule.

| Mã | Khi nào |
| --- | --- |
| `LEDGER_MISSING` | Quyết định `accepted`, `superseded` hoặc `deprecated` chưa có mục nào. `draft` không cần ghi |
| `LEDGER_STALE` | File đã đổi so với mục mới nhất |
| `LEDGER_ORPHAN` | File bị xoá mà sổ chưa ghi `removed` |
| `DATE_MISSING` | Quyết định `accepted` thiếu `date`, hoặc waiver thiếu `approved_on` |
| `PROCESS_LEDGER` | PR sửa, xoá hoặc đổi tên một mục đã có |

Dự án đã có quyết định thì mở sổ một lần:

```bash
python tools/decisions_ledger.py record --all --reason "Mở sổ"
```

Dùng Claude Code thì không cần nhớ các lệnh trên: sửa xong gõ
`/decision-stack:save`. Để `git commit` tự kiểm tra, cài hook một lần bằng
`pip install pre-commit` rồi `pre-commit install`.

Giới hạn: sổ chỉ biết lịch sử từ lúc mở; trước đó nằm trong git. `date` của mục
lấy theo đồng hồ máy người ghi (`--today` để ghi ngày khác, không được sớm hơn
mục trước). Waiver không có mục sổ riêng.

## Danh mục subject

Hai rule chỉ được so xung đột khi mang cùng `subject`, nên tên phải nhất quán.
`subjects.yml` là danh mục duy nhất, và một rule chỉ được dùng subject có trong
đó:

```yaml
namespaces:
  money:
    description: Tiền, số dư, giao dịch, hóa đơn
    sensitive: true           # chạm vào mà không ở L1 thì cần người xác nhận layer
subjects:
  money.price.tax_basis:
    description: Giá niêm yết đã gồm hay chưa gồm VAT
    aliases: [product.price.tax_basis]   # tên dễ viết nhầm
```

Một subject có thể khai thêm `values` để giới hạn giá trị của rule.

| Mã | Khi nào |
| --- | --- |
| `SUBJECT_UNKNOWN` | Subject chưa có trong danh mục. Thông báo gợi ý tên gần nhất |
| `SUBJECT_ALIAS` | Rule dùng một alias. Thông báo chỉ sang tên chuẩn |
| `SUBJECT_VALUE` | Giá trị của rule không nằm trong `values` |
| `SUBJECT_CATALOG` | Danh mục tự mâu thuẫn: namespace chưa khai, alias trùng |

Khi cần subject mới, tìm trong `generated/subjects.md` trước (trang này liệt kê
mọi subject, rule đang dùng và các tên không nên dùng), rồi thêm vào
`subjects.yml` trong cùng PR với quyết định.

## Các quy tắc được cưỡng chế thế nào

### Layer thấp thắng

Layer lấy từ thư mục, không lấy từ front matter, nên không khai gian được.
`depends_on` chỉ được trỏ tới layer thấp hơn hoặc bằng, và bắt buộc với L4, L5.

Hai rule cùng `subject`, có scope giao nhau, bị coi là mâu thuẫn khi cả hai yêu
cầu giá trị khác nhau, hoặc một bên `MUST_NOT` đúng thứ bên kia yêu cầu.

- Khác layer: rule ở layer cao bị báo `SHADOWED` và CI fail, cho tới khi sửa
  rule đó hoặc có waiver còn hạn.
- Cùng layer: scope hẹp hơn thắng, rồi `date` mới hơn thắng. Rule thua nhận
  cảnh báo `OVERRIDDEN`. Không giải được thì báo `CONFLICT_UNRESOLVED`, cần
  người quyết định.

### Dẫn chiếu trong phần mô tả

ID nhắc trong phần mô tả của quyết định `draft` hoặc `accepted` cũng được kiểm
(khối code được bỏ qua):

| Mã | Khi nào |
| --- | --- |
| `BODY_REF_UNKNOWN` | ID quyết định hoặc rule không tồn tại |
| `BODY_REF_SUPERSEDED` | Nhắc quyết định đã `superseded`, trừ khi chính nó là bản thay thế |
| `BODY_REF_LAYER` | Nhắc tới quyết định ở layer cao hơn |

Dòng trích dẫn `>` dùng để ghi nguồn gốc (ví dụ `> Tách từ SPEC-...`), nên
được phép nhắc layer cao hơn.

### Sửa L1, L2 cần quy trình riêng (bước 2)

- `CODEOWNERS` khai một người duyệt chung (`@Barry0501`) cho mọi file trong kho,
  không tách riêng người duyệt cho L1, L2, waiver, schema, công cụ hay
  `subjects.yml`.
- `decisions_process.py` chạy trong CI của PR: nếu PR đụng tới L1 hoặc L2 thì
  phải kèm một ADR `adr/ADR-NNNN-<tên>.md` nhắc tới ID của từng quyết định bị
  sửa, và PR phải mang label `low-layer-change`.
- Với mọi PR, ADR được thêm hoặc sửa phải có trạng thái `chấp nhận` hoặc
  `từ chối` (`PROCESS_ADR_STATUS`). ADR bị từ chối không được tính là ADR kèm theo.

Việc cần làm tay một lần trên GitHub:

1. Bật branch protection cho `main`: bắt buộc PR, "Require review from Code
   Owners", và status check `validate`.
2. Tạo label `low-layer-change`, chỉ để người có quyền duyệt layer thấp gắn.

### Waiver có hạn (bước 3)

```yaml
id: WVR-<năm>-<3 số>
target_rule: <ID rule được miễn áp dụng>
granted_to: <ID rule, ID quyết định hoặc module được phép lệch>
reason: <vì sao phải lệch>
approver: <người duyệt>
expires: <YYYY-MM-DD, còn hiệu lực hết ngày này>
```

Waiver nhắm vào rule L1 bị từ chối (`WAIVER_L1`). Khi quá ngày `expires`,
waiver tự mất tác dụng: rule lệch chuẩn bị báo `SHADOWED` trở lại.

### Invariant (bước 4)

Mỗi quyết định L1 phải có ít nhất một rule có cấu trúc, viết đủ rõ để kiểm
chứng được. Số invariant bị giới hạn bởi `limits.max_l1_decisions`.

### Effective rules (bước 5)

`generated/effective-rules/<module>.md` là bộ quy tắc hiệu lực cuối cùng của
từng module, đã áp dụng thứ tự ưu tiên và waiver. Dev, QA và AI agent chỉ cần
đọc file này. `generated/precedence-graph.md` vẽ đồ thị `depends_on`. CI fail
nếu `generated/` chưa được sinh lại sau khi sửa quyết định.

### Phân loại layer (bước 5)

`decisions_classify.py` so layer khai báo với ba nguồn:

| Nguồn | Lấy từ đâu | Khi lệch |
| --- | --- | --- |
| Rubric | Trường `rubric`, chấm bằng luật cố định | Cần người xác nhận |
| Tín hiệu máy đo | Scope, số quyết định phụ thuộc, từ khóa, chủ đề nhạy cảm, lịch sử git | Ghi chú tham khảo |
| LLM (`--llm`) | Claude đọc nội dung, không được cho biết layer khai báo | Ghi chú tham khảo |

Cần `layer_confirmed_by: <tên>` trong front matter khi quyết định nằm ở L1 hoặc
L2, khi rubric lệch layer khai báo, hoặc khi rule chạm chủ đề nhạy cảm
(namespace có `sensitive: true` trong `subjects.yml`) mà không nằm ở L1. Thiếu thì CI fail với verdict
`flag_for_human`. Các quyết định đã được xác nhận được đưa cho LLM làm ví dụ mẫu.

Chạy với LLM:

```bash
pip install -r requirements-llm.txt
```

```bash
python tools/decisions_classify.py --llm --all
```

Cần đăng nhập API trước (`ant auth login`, hoặc đặt `ANTHROPIC_API_KEY`). Trong
CI, bước này chỉ chạy khi repo có secret `ANTHROPIC_API_KEY` và không chặn merge.

### Đo độ chính xác của phân loại

`decisions_eval.py` lấy mọi quyết định `accepted` có `layer_confirmed_by` làm bộ
đánh giá, coi layer theo thư mục là đáp án, rồi báo tỷ lệ đúng của rubric,
heuristic và LLM, kèm từng quyết định bị xếp sai, quá thấp hay quá cao.

```bash
python tools/decisions_eval.py --llm
```

Cách đọc kết quả:

- Rubric do chính tác giả điền, và người xác nhận đã thấy nó, nên tỷ lệ của
  rubric thường cao hơn thực tế. LLM không được cho biết layer lẫn rubric của
  quyết định đang đo, và quyết định đó không nằm trong ví dụ mẫu.
- Heuristic được tính đúng khi đáp án nằm trong các layer nó cho là hợp lý, nên
  phải đọc cùng số layer trung bình: càng nhiều layer thì tỷ lệ càng ít nghĩa.
- Cần vài chục quyết định, đủ cả 5 layer, thì tỷ lệ mới đáng tin.

### Soát bằng Claude Code, không cần API key

Trong một session Claude Code mở tại repo này, gõ:

```text
/review-decisions
```

Lệnh này (định nghĩa ở `.claude/commands/review-decisions.md`) soát các quyết
định thay đổi trên nhánh hiện tại ở ba chỗ mà công cụ tự động không bắt được:
layer có đúng với nội dung không, mâu thuẫn nằm trong văn xuôi, và subject
trùng nghĩa dưới tên khác. Kết quả là nhận xét tham khảo cho người duyệt.

| Cách gọi | Phạm vi |
| --- | --- |
| `/review-decisions` | Quyết định thay đổi so với `origin/main` |
| `/review-decisions all` | Mọi quyết định đang `draft` hoặc `accepted` |
| `/review-decisions SPEC-PRD-001` | Chỉ các ID nêu ra |
| thêm `--comment` | Đăng báo cáo thành comment lên PR của nhánh |

Lệnh không tự chạy trên PR; phải có người gọi.

## Điểm kích hoạt

| Lúc nào | Chạy gì |
| --- | --- |
| pre-commit (`.pre-commit-config.yaml`) | `decisions_validate.py`, `decisions_generate.py --check` |
| PR và push lên `main` (`decisions.yml`) | Test, validate, generate `--check`, classify, quy trình L1/L2 |
| Hằng đêm (`decisions-nightly.yml`) | `decisions_validate.py --strict-dates`: waiver hết hạn và `review_by` quá hạn thành lỗi, job mở hoặc cập nhật một issue |

## Giới hạn

- Máy chỉ bắt được xung đột giữa các rule có cấu trúc và cùng `subject`. Mâu
  thuẫn nằm trong văn xuôi thì không bắt được.
- Danh mục subject chặn tên gõ sai và alias đã biết, nhưng không chặn được việc
  thêm một subject mới trùng nghĩa với subject đã có dưới một tên khác hẳn.
  Chỗ đó dựa vào người duyệt `subjects.yml`.
- Tín hiệu từ khóa trong phân loại layer khá thô, nên chỉ dùng làm ghi chú.
- Branch protection và label không cấu hình được từ file trong repo.
