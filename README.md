# decision-stack

Kho quyết định phân cấp 5 layer, trong đó layer thấp thắng khi xung đột. Mỗi
quyết định là một file Markdown có front matter YAML, vị trí thư mục là layer,
và CI kiểm tra các quy tắc như kiểm tra code.

| Layer | Thư mục | Tiền tố ID | Nội dung |
| --- | --- | --- | --- |
| L1 | `L1-invariants` | `INV-` | Điều luôn đúng. Không có ngoại lệ, bắt buộc có check |
| L2 | `L2-principles` | `PRN-` | Nguyên tắc kiến trúc |
| L3 | `L3-standards` | `STD-` | Chuẩn dùng chung cho nhiều module |
| L4 | `L4-specs` | `SPEC-` | Quy tắc và hành vi của một module |
| L5 | `L5-local` | `LOC-` | Quyết định cục bộ, gần code nhất |

Các file trong `decisions/`, `waivers/` và `checks/` hiện là **dữ liệu mẫu**
lấy từ tài liệu thiết kế. Thay chúng bằng quyết định thật của dự án.

## Cấu trúc

```text
decisions/L1-invariants/ ... L5-local/   quyết định, mỗi file một quyết định
waivers/WVR-2026-007.yml                 ngoại lệ có thời hạn
checks/L1/, checks/L3/                   check chạy trên code, gắn với rule
adr/                                     ADR, bắt buộc khi sửa L1 hoặc L2
schemas/                                 JSON Schema của quyết định và waiver
generated/                               sinh tự động, không sửa tay
decision-stack.yml                       module, lĩnh vực, giới hạn
subjects.yml                             danh mục subject dùng chung, chủ đề nhạy cảm
tools/                                   các công cụ bên dưới
CODEOWNERS                               ai duyệt phần nào
.claude/commands/review-decisions.md     lệnh soát bằng Claude Code
```

## Công cụ

Cài đặt một lần:

```bash
pip install -r requirements.txt
```

| Lệnh | Việc làm | Chặn merge khi |
| --- | --- | --- |
| `python tools/decisions_validate.py` | Cấu trúc, `depends_on`, waiver, check, xung đột | Có lỗi |
| `python tools/decisions_generate.py` | Sinh `generated/`; thêm `--check` để chỉ kiểm tra | `generated/` lỗi thời |
| `python tools/decisions_classify.py` | Đối chiếu layer khai báo với rubric và tín hiệu máy đo | Thiếu người xác nhận layer |
| `python tools/run_checks.py --target <code>` | Chạy check của các rule lên một thư mục code | Có vi phạm |
| `python tools/decisions_process.py --base origin/main` | Quy trình sửa L1, L2 trong một PR | Thiếu ADR hoặc label |
| `python -m unittest discover -s tests` | Test của chính các công cụ | Test hỏng |

Mọi công cụ thoát mã 0 khi đạt, 1 khi có lỗi, 2 khi không chạy được, và nhận
`--today YYYY-MM-DD` để thử trước tình huống hết hạn. Trên GitHub Actions lỗi
được in dạng annotation, hiện ngay trên file trong PR.

## Viết một quyết định

```yaml
---
id: STD-API-012
title: Định dạng lỗi API
layer: 3                      # phải khớp thư mục
status: accepted              # draft | accepted | superseded | deprecated
date: 2026-03-10              # dùng cho tie-breaker "mới hơn thắng"
owners: [platform-team]
scope: [api]                  # "*", module hoặc lĩnh vực trong decision-stack.yml
depends_on: [INV-002, PRN-001]
review_by: 2027-06-30
rubric:                       # đáp án bộ câu hỏi phân loại layer
  harmful_if_violated: false
  machine_checkable: true
  cross_module_guidance: false
  shared_convention: true
  single_module_behavior: false
rules:
  - id: STD-API-012.R1
    subject: api.error.format
    modality: MUST            # MUST | MUST_NOT | SHOULD | VALUE
    value: RFC7807 problem+json
    check: checks/L3/api_error_format.py
---
Mô tả bằng văn xuôi, lý do, ví dụ.
```

ID có dạng `<tiền tố>[-<NHÓM>]-<3 chữ số>`, và tên file bắt đầu bằng ID. Chỉ
quyết định `accepted` mới có hiệu lực: rule của `draft` không tham gia xung đột
hay `effective-rules`.

`scope` quyết định rule áp dụng cho module nào. Trong `decision-stack.yml`,
mỗi module khai các lĩnh vực nó có. Rule có scope là một lĩnh vực (ví dụ `api`)
áp dụng cho mọi module có lĩnh vực đó; `"*"` áp dụng cho tất cả.

## Danh mục subject

Hai rule chỉ được so xung đột khi mang cùng `subject`, nên tên phải nhất quán.
`subjects.yml` là danh mục duy nhất, và một rule chỉ được dùng subject có trong
đó:

```yaml
namespaces:
  auth:
    description: Xác thực, phân quyền, phiên đăng nhập, token
    sensitive: true           # chạm vào mà không ở L1 thì cần người xác nhận layer
subjects:
  auth.permission.default:
    description: Kết quả phân quyền khi không có quyền nào được cấp tường minh
    aliases: [auth.default_permission]   # tên dễ viết nhầm
    values: [deny, allow]                # tùy chọn: giới hạn giá trị của rule
```

| Mã | Khi nào |
| --- | --- |
| `SUBJECT_UNKNOWN` | Subject chưa có trong danh mục. Thông báo gợi ý tên gần nhất |
| `SUBJECT_ALIAS` | Rule dùng một alias. Thông báo chỉ sang tên chuẩn |
| `SUBJECT_VALUE` | Giá trị của rule không nằm trong `values` |
| `SUBJECT_CATALOG` | Danh mục tự mâu thuẫn: namespace chưa khai, alias trùng |

Khi cần subject mới, tìm trong `generated/subjects.md` trước (trang này liệt kê
mọi subject, rule đang dùng và các tên không nên dùng), rồi thêm vào
`subjects.yml` trong cùng PR với quyết định. `subjects.yml` có CODEOWNERS riêng,
nên việc thêm tên mới luôn qua một người duyệt.

## Các quy tắc được cưỡng chế thế nào

### Layer thấp thắng

Layer lấy từ thư mục, không lấy từ front matter, nên không khai gian được.
`depends_on` chỉ được trỏ tới layer thấp hơn hoặc bằng.

Hai rule cùng `subject`, có scope giao nhau, bị coi là mâu thuẫn khi cả hai yêu
cầu giá trị khác nhau, hoặc một bên `MUST_NOT` đúng thứ bên kia yêu cầu.

- Khác layer: rule ở layer cao bị báo `SHADOWED` và CI fail, cho tới khi sửa
  rule đó hoặc có waiver còn hạn.
- Cùng layer: scope hẹp hơn thắng, rồi `date` mới hơn thắng. Rule thua nhận
  cảnh báo `OVERRIDDEN`. Không giải được thì báo `CONFLICT_UNRESOLVED`, cần
  người quyết định.

### Sửa L1, L2 cần quy trình riêng (bước 2)

- `CODEOWNERS` yêu cầu người duyệt cấp cao cho L1, L2, waiver, schema và công cụ.
- `decisions_process.py` chạy trong CI của PR: nếu PR đụng tới L1 hoặc L2 thì
  phải kèm một ADR `adr/ADR-NNNN-<tên>.md` nhắc tới ID của từng quyết định bị
  sửa, và PR phải mang label `low-layer-change`.

Việc cần làm tay một lần trên GitHub:

1. Thay các tên `@your-org/...` trong `CODEOWNERS` bằng team thật.
2. Bật branch protection cho `main`: bắt buộc PR, "Require review from Code
   Owners", và status check `validate`.
3. Tạo label `low-layer-change`, chỉ để người có quyền duyệt layer thấp gắn.

### Waiver có hạn (bước 3)

```yaml
id: WVR-2026-007
target_rule: STD-API-012.R1   # rule được miễn áp dụng
granted_to: LOC-ORD-022.R1    # rule, quyết định hoặc module được phép lệch
reason: Đối tác tích hợp export chưa chuyển sang RFC 7807.
approver: <người duyệt>
expires: 2027-06-30           # còn hiệu lực hết ngày này
```

Waiver nhắm vào rule L1 bị từ chối (`WAIVER_L1`). Khi quá ngày `expires`,
waiver tự mất tác dụng: rule lệch chuẩn bị báo `SHADOWED` trở lại và check trên
code của module được miễn lại fail.

### Check chạy trên code (bước 4)

Mỗi rule L1 bắt buộc có `check`, và file đó phải tồn tại. Số invariant bị giới
hạn bởi `limits.max_l1_decisions`. Một check là một file Python nhận thư mục
code làm tham số, thoát 0 khi đạt:

```bash
python tools/run_checks.py --target ../my-app --module orders
```

`--module` cho phép waiver cấp cho module đó miễn một vi phạm cho tới khi hết
hạn, và giới hạn việc xét độ phủ vào các rule áp dụng cho module đó.

Không phải rule nào cũng viết được check dùng chung. Rule nghiệp vụ ở L4 thường
được kiểm chứng bằng test của chính module. Vì vậy một rule có hai cách để có
bằng chứng trên code:

1. Trường `check` trỏ tới một file trong `checks/` (bắt buộc với L1).
2. Một test trong repo code gắn annotation ngay phía trên:

```python
# @rule SPEC-ORD-004.R2
def test_creator_cannot_approve_own_order(self):
    ...
```

Rule ở layer trong `coverage.required_layers` (mặc định L1 đến L4) mà thiếu cả
hai thì `run_checks.py` báo `CHƯA PHỦ` và thoát mã 1. Rule ở layer khác chỉ
được liệt kê. Rule đã bị ghi đè, hoặc đang được waiver miễn cho module, không
cần bằng chứng. Annotation trỏ tới rule không tồn tại cũng là lỗi. Dùng
`--no-coverage` khi chỉ muốn chạy check.

`generated/check-coverage.md` liệt kê rule nào có check trong repo này, rule
nào phải dựa vào test gắn `@rule`, và check nào không gắn rule nào.

Ba check mẫu:

| Check | Rule | Kiểm tra |
| --- | --- | --- |
| `checks/L1/no_negative_balance.py` | `INV-001.R1` | Bảng SQL có cột `balance` phải có `CHECK (balance >= 0)` |
| `checks/L1/authz_never_bypassed.py` | `INV-002.R1` | Mọi operation OpenAPI yêu cầu xác thực, trừ khi ghi `x-public: true` |
| `checks/L3/api_error_format.py` | `STD-API-012.R1` | Response 4xx, 5xx dùng `application/problem+json` |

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
| `/review-decisions SPEC-ORD-004` | Chỉ các ID nêu ra |
| thêm `--comment` | Đăng báo cáo thành comment lên PR của nhánh |

Lệnh không tự chạy trên PR; phải có người gọi.

## Điểm kích hoạt

| Lúc nào | Chạy gì |
| --- | --- |
| pre-commit (`.pre-commit-config.yaml`) | `decisions_validate.py`, `decisions_generate.py --check` |
| PR và push lên `main` (`decisions.yml`) | Test, validate, generate `--check`, classify, check trên fixture, quy trình L1/L2 |
| Hằng đêm (`decisions-nightly.yml`) | `decisions_validate.py --strict-dates`: waiver hết hạn và `review_by` quá hạn thành lỗi, job mở hoặc cập nhật một issue |
| Release gate | `decisions_validate.py`: không còn rule `SHADOWED` thiếu waiver |

## Giới hạn

- Máy chỉ bắt được xung đột giữa các rule có cấu trúc và cùng `subject`. Mâu
  thuẫn nằm trong văn xuôi thì không bắt được.
- Danh mục subject chặn tên gõ sai và alias đã biết, nhưng không chặn được việc
  thêm một subject mới trùng nghĩa với subject đã có dưới một tên khác hẳn.
  Chỗ đó dựa vào người duyệt `subjects.yml`.
- Annotation `@rule` là lời khai của người viết test: công cụ thấy test có gắn
  rule, nhưng không biết test đó có thật sự kiểm chứng rule hay không, và không
  tự chạy test của module (CI của repo code làm việc đó).
- `run_checks.py` mới chạy được check Python. Check loại khác (Rego, Spectral)
  bị báo bỏ qua, và là lỗi khi dùng `--strict`.
- Tín hiệu từ khóa trong phân loại layer khá thô, nên chỉ dùng làm ghi chú.
- Branch protection và label không cấu hình được từ file trong repo.
