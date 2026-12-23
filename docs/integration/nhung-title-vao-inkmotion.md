# Nối API gợi ý title vào InkMotion

Dành cho người làm `inkmotion-platform`. Viết 23/12/2026, đối chiếu code `develop` tại `6e8d1ae7`. Phần đánh dấu **[Đề xuất]** chưa có
trong InkMotion và chờ người giữ module Listing duyệt. Chi tiết từng trường API: [api-curl.md](api-curl.md) mục 9.

> **Chỉ nối để thử nội bộ, chưa mở cho seller.** Agent title chưa chấm mù vòng nào; khi chạy thử nó còn bỏ sót câu chữ chính trên áo.
> API cần agent từ bản **0.4.0**: gọi `/health`, có `title_prompt_version` mới dùng được.

## 1. Luồng

```
Form listing ── bấm "Gợi ý tên" ──► server action (kiểm quyền)
                                        │
                                        ▼
                             task Trigger.dev suggest-listing-titles
                                        │ ký link R2 60 giây
                                        ├─ POST /v1/title-suggestions ──► agent tải ảnh, trả id
                                        ├─ GET  /v1/title-suggestions/{id}, cách 5 giây
                                        ▼
                             ghi bảng gợi ý ──► form đọc, hiện title ──► seller chọn ──► điền ô Name
```

Cùng khuôn với "Suggest colors": chép `trigger/src/mockup/suggest-colors.ts` và các file đi kèm rồi đổi phần dưới đây.
AI chỉ đề xuất (ADR-0003): không tự ghi `listing_products.title`, seller chọn mới điền.

## 2. Cấu hình

Dùng lại hai biến đã có, không thêm biến mới.

| Biến | Giá trị |
|---|---|
| `DESIGN_AGENT_URL` | Production: `https://agent.inkmotion.asia`. `docs/ENVIRONMENT-KEYS.md` đang ghi tên miền cũ `agent.dragons.asia`, cần sửa |
| `DESIGN_AGENT_API_KEY` | Khoá do bên agent gửi riêng, mỗi môi trường một khoá |

Chỉ task Trigger.dev được giữ khoá. Trình duyệt không gọi thẳng agent.

## 3. Lấy dữ liệu gửi đi

| Trường API | Bắt buộc | Lấy từ InkMotion |
|---|---|---|
| `design_url` | có | Ký `design_files.r2_key`. 60 giây là đủ vì agent tải ngay lúc nhận. Chọn mặt có hình chính |
| `product_type` | có | Đổi từ `standard_styles.code`, bảng bên dưới |
| `style_code` | | `standard_styles.code` |
| `material` | | **Chưa có cột.** Không chắc thì bỏ, đừng đoán: title ghi chất liệu không có ở đây sẽ bị loại |
| `blank_brand` | | **Chưa có cột.** Phải khớp kiểu áo: `G5000` là Gildan, `C1717` là Comfort Colors |
| `personalization` | | Gửi `unknown` khi chưa có dữ liệu |
| `occasion`, `niche` | | **Chưa có cột [Đề xuất]:** hai ô tuỳ chọn cho seller nhập lúc bấm gợi ý. Phải đúng với hình |
| `design_name` | | `design_projects.title`, chỉ khi là tên thật, không phải mã file |
| `main_keyword` | | **Để trống**, trừ khi seller tự nhập. Title nào thiếu nguyên cụm này sẽ bị loại |
| `original_title` | | Tên seller đang gõ, khi họ chọn "viết lại". Bỏ trống thì viết mới |

Ô trống thì bỏ trường hoặc gửi `null`. Trường lạ bị từ chối (422).

**Mã kiểu áo → `product_type`** (các mã agent đã có trong bảng màu chuẩn):

| Mã | `product_type` |
|---|---|
| `G5000`, `G5000B`, `G5000L`, `C1717` | `tshirt` |
| `G18000`, `G18000B` | `sweatshirt` |
| `G18500`, `G18500B` | `hoodie` |
| `G2200` | `tank` |
| `G2400` | `longsleeve` |

Mã khác: thêm vào bảng khi biết chắc loại áo. Chưa có trong bảng thì tắt nút, vì sai loại áo làm title sai.

**Ví dụ đầu vào sai đã gặp khi thử:** áo Giáng sinh "All Booked For Christmas" mà gửi `occasion: Mother's Day`,
`main_keyword: Mama Bear Shirt`. Cả 3 title đều qua luật nhưng nói về Mama Bear và Mother's Day. Agent không phát hiện được thông tin
lệch với hình.

## 4. Code gọi API

Thêm vào `packages/integrations/src/ai-design-agent/` (kèm mock như `mock.ts`):

```ts
import { IntegrationError, createHttpClient, type ErrorClassification } from "../http";
import { DESIGN_AGENT_PROVIDER, type AgentRunStatus, type DesignAgentConfig } from "./types";

export type TitleProductType = "tshirt" | "sweatshirt" | "hoodie" | "tank" | "longsleeve";

export interface TitleRequest {
  design_url: string;
  product_type: TitleProductType;
  style_code?: string | null;
  audience?: string | null;
  material?: string | null;
  blank_brand?: string | null;
  personalization?: "yes" | "no" | "unknown";
  occasion?: string | null;
  niche?: string | null;
  design_name?: string | null;
  main_keyword?: string | null;
  keywords?: string[];
  original_title?: string | null;
}

export interface SuggestedTitle {
  rank: number;
  title: string;
  char_count: number;
  length_group: "short" | "long" | "free";
  main_keyword: string;
  passed: boolean;
  severe: boolean;
  violations: { code: string; level: "error" | "warning" | "hint"; message: string }[];
}

export interface TitleRun {
  id: string;
  status: AgentRunStatus;
  result: {
    design_id: string;
    mode: "new" | "rewrite";
    needs_review: boolean;
    titles: SuggestedTitle[];
    note: string | null;
    attempt_count: number;
    rule_version: string;
    prompt_version: string;
    ai_model: string | null;
    latency_ms: number;
  } | null;
  error: { code: string; message: string } | null;
}

const isObject = (v: unknown): v is Record<string, unknown> => typeof v === "object" && v !== null;

function classifyError(status: number, body: unknown): ErrorClassification | undefined {
  const error = isObject(body) && isObject(body.error) ? body.error : null;
  if (!error || typeof error.code !== "string") return undefined;
  return { providerCode: error.code, retryable: status === 429 || status >= 500 };
}

/** Checks the parts the task relies on; a title row that is not of this shape fails the whole answer. */
function readTitleRun(body: unknown): TitleRun {
  const run = body as TitleRun;
  const statuses: readonly unknown[] = ["queued", "running", "completed", "failed"];
  const ok =
    isObject(body) &&
    typeof body.id === "string" &&
    statuses.includes(body.status) &&
    (body.status !== "completed" ||
      (Array.isArray(run.result?.titles) && run.result.titles.every((t) => typeof t?.title === "string" && typeof t.passed === "boolean")));
  if (!ok) throw new IntegrationError({ provider: DESIGN_AGENT_PROVIDER, code: "invalid_response", retryable: false });
  return run;
}

export function createTitleAgentClient(cfg: DesignAgentConfig) {
  const http = createHttpClient({
    provider: DESIGN_AGENT_PROVIDER,
    baseUrl: cfg.baseUrl,
    fetch: cfg.fetch,
    sleep: cfg.sleep,
    defaultHeaders: { authorization: `Bearer ${cfg.apiKey}` },
  });
  return {
    async create(request: TitleRequest, idempotencyKey: string): Promise<TitleRun> {
      const res = await http.request<unknown>({
        method: "POST",
        path: "/v1/title-suggestions",
        headers: { "idempotency-key": idempotencyKey },
        json: request,
        retry: false, // the task decides, with a fresh link and the same key
        timeoutMs: 90_000, // the agent downloads the design before it answers; the shared default is 15 s
        classifyError,
      });
      return readTitleRun(res.data);
    },
    async get(id: string): Promise<TitleRun> {
      const res = await http.request<unknown>({ method: "GET", path: `/v1/title-suggestions/${encodeURIComponent(id)}`, classifyError });
      return readTitleRun(res.data);
    },
  };
}
```

## 5. Task `suggest-listing-titles` [Đề xuất]

1. Đọc file và kiểu áo bằng service role. Web chỉ gửi id và các ô seller nhập, sau khi đã kiểm quyền như `startColorSuggestion`.
2. Ký link, gọi `create`, **lưu `id` của agent ngay**.
3. Gọi `get` cách 5 giây bằng `wait.for`, tối đa **10 phút**, đến khi `completed` hoặc `failed`.
4. Ghi kết quả hoặc mã lỗi vào bảng gợi ý.

**Thời gian:** các lượt đã đo mất 11–23 giây. Agent mặc định xử lý **một** lượt title mỗi lần, nên nhiều người bấm cùng lúc thì phải chờ.

**`Idempotency-Key`** (tối đa 200 ký tự):

```ts
const key = createHash("sha256").update(JSON.stringify([designFileId, fileSha256, fields, press])).digest("hex");
const idempotencyKey = `inkmotion:title:${key}`;
```

- `fields`: mọi trường gửi đi **trừ `design_url`**, vì link ký mới mỗi lần.
- `press`: id của lần bấm. Trigger chạy lại **cùng lần bấm** thì giữ nguyên, để không gọi AI hai lần.
- Seller bấm "Gợi ý lại", hoặc lượt trước `failed`: dùng `press` mới. Khoá cũ sẽ trả lại đúng kết quả cũ, kể cả lượt hỏng.

## 6. Lỗi

| Nhận được | Làm gì |
|---|---|
| 400, 422 `invalid_input` | Dữ liệu sai, không thử lại |
| 401 `unauthorized` | Sai khoá, báo người phụ trách cấu hình |
| 404 `not_found` khi `POST` | Agent chưa lên 0.4.0 |
| 409 `idempotency_conflict` | Khoá đã dùng cho nội dung khác: lỗi cách tạo khoá |
| 502 `download_failed` | Ký link mới, thử lại 1 lần, cùng khoá |
| 503 `ai_unavailable` | Chờ 30 giây, thử lại tối đa 2 lần, cùng khoá |
| `status: failed` | Báo "Chưa gợi ý được, thử lại", dùng `press` mới |

Agent lỗi thì form vẫn dùng bình thường, seller tự gõ tên.

## 7. Bảng lưu gợi ý [Đề xuất]

Tạo bảng riêng, vd. `listing_title_suggestions`. **Không dùng chung `design_agent`**: bảng đó bắt buộc có `set_id` và `meta` theo màu.
Theo mẫu migration `20261216600000_m05_design_agent.sql` (RLS, chỉ service role ghi, chặn ghi khi đóng vai):

| Cột | Ghi chú |
|---|---|
| `design_file_id`, `file_sha256` | File đã gửi; sha256 khác hiện tại thì gợi ý đã cũ |
| `trigger_run_id` | Duy nhất, mỗi lần chạy một dòng |
| `agent_run_id` | `id` agent trả, để tra lỗi |
| `status` | `running`, `completed`, `failed` |
| `request` | Các trường đã gửi, **không có `design_url`** |
| `result`, `error_code` | Nguyên `result` của agent, gồm `rule_version`, `prompt_version`, `ai_model` (ADR-0003) |
| `picked_title` | Title seller chọn, để sau này đo chất lượng agent |
| `requested_by`, `created_at`, `updated_at` | |

## 8. Màn hình [Đề xuất]

Đặt nút cạnh ô Name trong `apps/web/components/listing-products/form.tsx` (`data-testid="listing-product-title"`).

- Chỉ hiện title có **`passed: true`**, theo thứ tự `rank`, kèm số ký tự.
- `violations` mức `warning` hiện dưới title. Mức `hint` có thể ẩn. `message` chỉ có tiếng Việt; giao diện tiếng Anh thì dịch theo `code`.
- `needs_review: true`: báo "Chưa có gợi ý dùng được", không hiện title.
- Seller chọn thì gọi `setTitle(title)` và `setTitleTouched(true)`, để mẫu listing không ghi đè. Vẫn sửa tay được.
- Cảnh báo trademark (`TrademarkNameWarning`) tự chạy lại theo tên mới, giữ nguyên.
- Nhắc seller **so title với hình trước khi chọn**.

**`passed: true` không có nghĩa là an toàn bản quyền.** Agent chỉ kiểm chữ trong title với 53 tên, không cảnh báo hình trên áo.

## 9. Kiểm trước khi mở

- [ ] `/health` của môi trường đó có `title_prompt_version`
- [ ] Gọi thử một design thật bằng link R2, nhận 3 title
- [ ] Chạy lại task cùng lần bấm: cùng `id`, không gọi AI lần hai
- [ ] Bấm "Gợi ý lại": ra `id` mới
- [ ] Tắt agent: form vẫn lưu listing được
- [ ] Người không có quyền với design không bấm và không đọc được gợi ý
- [ ] Link có chữ ký không nằm trong bảng, log hay lỗi
- [ ] Người phụ trách xem 20–30 design thật rồi mới quyết mở cho seller
