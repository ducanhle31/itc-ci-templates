// Bộ chuẩn ESLint mặc định Giai đoạn 1 cho Next.js / JS-TS tại ITC
// Khi ITC ban hành Bộ nguyên tắc an toàn Web riêng, mở rộng trực tiếp tại đây (@v1.1)
export default [
  {
    rules: {
      // Lỗi bắt buộc (Chặn cứng)
      "no-eval": "error",
      "no-implied-eval": "error",
      "no-undef": "error",
      "react/no-danger": "error",

      // Cảnh báo định dạng / chất lượng nhẹ (Vẫn Đạt ở GĐ1)
      "no-unused-vars": "warn",
      "no-console": "warn"
    }
  }
];
