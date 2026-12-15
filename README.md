# ITC CI Templates — Kho Luồng Kiểm tra Mã nguồn Tĩnh Dùng Chung (Giai đoạn 1)

Kho này chứa **toàn bộ logic, bộ quy tắc và script kiểm tra mã nguồn tĩnh (CI Giai đoạn 1)** dùng chung cho **100% kho mã nguồn** thuộc TT CNTT (ITC).

---

## 1. Cách Tổ chức giữa Kho Dùng Chung & Từng Site (Repo Dự án)

### A. Kho dùng chung (`<org-itc>/itc-ci-templates`) — Chỉ có 01 kho duy nhất
Chứa toàn bộ phần nặng & dùng chung, quản lý theo phiên bản khóa chặt (`v1`, `v1.1` hoặc commit SHA):

```text
itc-ci-templates/
├── .github/workflows/ci-static-gate.yml   # Luồng kiểm tra dùng chung (Reusable Workflow)
├── caller-templates/
│   ├── ci.yml                             # Tệp gọi mẫu (~15 dòng) dán vào từng site
│   └── .itc-ci-allowlist.yml.example      # Tệp cấu hình ngoại lệ riêng cho từng site (tùy chọn)
├── configs/
│   ├── .gitleaks.toml                     # Quét bí mật chung (KEY-01)
│   ├── forbidden-files.json               # Tệp nhạy cảm, tệp rác, ngưỡng dung lượng (5 MB)
│   ├── .flake8                            # Chuẩn Python & PEP 8 cho Odoo
│   ├── semgrep-odoo-rules.yml             # Luật Semgrep ánh xạ mã quy tắc An toàn Odoo v1
│   └── eslint.base.mjs                    # Bộ chuẩn ESLint mặc định GĐ1 cho Next.js
└── scripts/
    ├── detect_stack.py                    # Job 0: Lấy diff PR & tự nhận diện công nghệ
    ├── check_forbidden_files.py           # Lớp A2: Chặn tệp nhạy cảm, tệp rác, vượt dung lượng
    ├── check_exception_comments.py        # Lớp A4: Kiểm cú pháp security-reviewed & security-gap
    ├── check_odoo_security.py             # Lớp B1: Kiểm CSV ACL, XML/QWeb, requirements.txt
    └── check_config_syntax.py             # Lớp B3: Kiểm cú pháp Dockerfile (:latest), YAML, JSON
```

### B. Cấu hình riêng trên TỪNG SITE (Repo dự án: Sambala, Website, API, Tài liệu…)
Mỗi site **KHÔNG copy script hay bộ luật** về repo của mình, chỉ đặt tối đa **1–2 tệp rất gọn**:

| Tệp trên repo dự án | Bắt buộc? | Mục đích & Cách tùy chỉnh theo từng site |
|---|---|---|
| `.github/workflows/ci.yml` | **Bắt buộc (100% site)** | Copy từ `caller-templates/ci.yml` (~15 dòng), chỉ cần sửa `<org-itc>` và giữ nguyên `@v1`. Có thể chỉnh tham số `mode: "warn"` trong 1–2 ngày đầu rồi đổi sang `"enforce"`. |
| `.itc-ci-allowlist.yml` | Tùy chọn | Chỉ tạo ở site đặc thù (ví dụ repo hạ tầng cần lưu tệp `.conf` không chứa bí mật) để khai báo danh sách tệp được miễn kiểm tra ở bước A2. |
| `eslint.config.*` / `tsconfig.json` | Chỉ cho site Next.js | Giữ nguyên cấu hình ESLint / TypeScript sẵn có của từng site Next.js; Plug-in B2 sẽ tự động chạy trên đó. |

---

## 2. Cách Thiết lập Trên GitHub Organization (Làm 1 lần duy nhất)

1. **Tạo kho Private `itc-ci-templates`** trong GitHub Organization của ITC và đẩy toàn bộ thư mục này lên nhánh `main`.
2. **Bật chia sẻ nội bộ Org:** Vào `itc-ci-templates → Settings → Actions → General → Access` → chọn **`Accessible from repositories in the organization`**.
3. **Đánh thẻ phiên bản khóa chặt `v1`:**
   ```bash
   git tag -a v1 -m "Release ITC Static CI Gate v1.0"
   git push origin v1
   ```
4. **Tạo 2 GitHub Ruleset cấp Organization** (trỏ vào duy nhất 1 Required Check là `ci-static-gate`, tắt bypass mặc định):
   - **`itc-project-branches`** (áp cho `project/*`, `develop`): Bắt buộc PR + `ci-static-gate` Đạt + `0` approval (Dev tự bấm Merge khi Xanh).
   - **`itc-main-branch`** (áp cho `main`): Bắt buộc PR + `ci-static-gate` Đạt + `>= 1` approval (Dev Lead duyệt).

---

## 3. Quy trình Nâng cấp An toàn Khi Mở rộng Bộ Quy tắc

- Khi thêm quy tắc mới (ví dụ bổ sung Bộ nguyên tắc an toàn Next.js hoặc thêm Plug-in PHP/Go):
  1. Phát triển và kiểm thử trên nhánh thử nghiệm của `itc-ci-templates` (các site đang trỏ `@v1` **không bị ảnh hưởng**).
  2. Kiểm thử thành công trên 1–2 repo đại diện → gắn tag mới (`v1.1` hoặc `v2`).
  3. Cập nhật đồng loạt tệp `.github/workflows/ci.yml` trên các site sang `@v1.1` (nếu có lỗi có thể quay ngược lại `@v1` ngay lập tức).
