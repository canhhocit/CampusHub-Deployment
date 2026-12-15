---
name: clean-architect-modul-monorepo
description: Thiết kế, chuẩn hóa hoặc tái cấu trúc kiến trúc thư mục Clean Architecture dạng Modular Monolith cho Backend (Java Spring Boot, Node.js Fastify/NestJS, Python FastAPI) và Feature-Sliced SPA cho Frontend (React/Vue + Vite), bao gồm quy tắc ranh giới module, tách DTO/Service/Model/Repository và giao tiếp bất đồng bộ qua Event. Kích hoạt khi người dùng yêu cầu thiết kế cấu trúc thư mục, scaffold dự án mới, chia package module monolith hoặc refactor code lộn xộn.
---

# Clean Architecture · Modular Monolith & Feature-Sliced Frontend

Skill này dùng để thiết kế cấu trúc thư mục sạch, tách bạch ranh giới nghiệp vụ và dễ bảo trì lâu dài cho các dự án phần mềm vừa và nhỏ (Modular Monolith thay vì Microservices phức tạp hoặc Flat Layer lộn xộn).

---

## 1. Nguyên tắc Cốt lõi

1. **Package-by-Feature ở cấp 1, Package-by-Layer ở cấp 2:**
   - Không gom toàn bộ `controller/`, `service/`, `repository/` của cả dự án vào 1 thư mục khổng lồ.
   - Chia cấp 1 theo **Module nghiệp vụ** (`auth`, `document`, `tax`, `library`, `admin`...).
   - Bên trong mỗi Module, nếu có từ **2 class trở lên** mỗi loại, tách rõ thành các sub-package: `controller/`, `dto/request/`, `dto/response/`, `service/`, `model/`, `repository/`, `mapper/`.
2. **Quy tắc Ranh giới Module (Module Boundary Rules):**
   - **Cấm gọi chéo `Repository` của module khác:** Module A muốn đọc/ghi dữ liệu thuộc Module B phải gọi qua `Service` công khai của Module B (hoặc dùng DTO trao đổi), tuyệt đối không inject `Repository` chéo.
   - **Không lộ `Entity` / `Model` ra khỏi Controller:** Controller chỉ nhận `Request DTO` (có validation) và trả `Response DTO` (ví dụ `Java record` hoặc `TypeScript type` / `Zod schema`).
   - **Tách rời tác vụ phụ bằng Event nội bộ:** Các hành động chéo như ghi `Audit Log`, gửi thông báo, cập nhật thống kê không nên inject `AuditService` vào mọi nơi — hãy bắn Domain Event (`ApplicationEventPublisher` trong Spring Boot hoặc EventEmitter/Bus) để module đích tự lắng nghe (`@EventListener`).
3. **Không Over-Engineering:**
   - Chỉ tạo `ServiceImpl` interface khi thực sự có từ 2 implementation trở lên; mặc định dùng concrete `@Service` class gọn nhẹ.
   - Chỉ tách multi-module Maven/Gradle vật lý khi dự án vượt ngưỡng team lớn; với Modular Monolith tiêu chuẩn, giữ 1 unit deploy duy nhất.

---

## 2. Cấu trúc Chuẩn Backend (Modular Monolith)

### 2.1. Java 21 + Spring Boot 3 (Maven / Gradle)

```text
<project>-backend/
├── pom.xml
├── Dockerfile
├── docker-compose.yml               # PostgreSQL, MinIO/Redis (dev local)
└── src/main/
    ├── resources/
    │   ├── application.yml
    │   └── db/migration/            # Flyway / Liquibase SQL migrations (V1__, V2__...)
    └── java/com/<org>/<app>/
        ├── Application.java
        ├── common/                  # Dùng chung toàn hệ thống (không chứa logic nghiệp vụ)
        │   ├── config/              # SecurityConfig, CorsConfig, StorageConfig (MinIO/S3)
        │   ├── event/               # Shared Domain Events (VD: ActivityEvent)
        │   ├── exception/           # GlobalExceptionHandler, BusinessException, ErrorCode
        │   ├── response/            # ApiResponse<T>, PageResponse<T>
        │   ├── security/            # JwtTokenProvider, JwtAuthFilter, UserPrincipal
        │   └── storage/             # ObjectStorageService (Presigned URL, Multipart)
        ├── <feature_a>/             # Module có Persistence (DB)
        │   ├── controller/          # REST Controllers (chỉ validate & gọi service)
        │   ├── dto/
        │   │   ├── request/         # Java record + Jakarta Validation (@NotBlank, @Valid)
        │   │   └── response/        # Java record
        │   ├── service/             # Business Logic + @Transactional
        │   ├── model/               # JPA @Entity, Enums, Domain logic
        │   ├── repository/          # Spring Data JPA Interfaces
        │   └── mapper/              # MapStruct / Static mapper
        ├── <feature_b>/             # Module thuần tích hợp ngoài (không có DB riêng)
        │   ├── controller/
        │   ├── dto/{request,response}/
        │   ├── client/              # HTTP Client gọi API bên thứ 3
        │   └── service/
        └── admin/
            ├── controller/
            ├── dto/{request,response}/
            ├── listener/            # @EventListener nhận event từ các module khác
            ├── service/
            ├── model/
            └── repository/
```

### 2.2. Node.js (Fastify / NestJS + TypeScript) & Python (FastAPI)

Áp dụng cùng nguyên tắc `<module>/`:
- **Node.js (Fastify + Drizzle):** `<module>/` gồm `routes.ts`, `schema.ts` (Zod/TypeBox), `service.ts`, `repository.ts`, `model.ts`. Dùng chung `common/` (`plugins/`, `errors/`, `storage/`, `events/`).
- **Python (FastAPI + SQLAlchemy):** `<module>/` gồm `router.py`, `schemas.py` (Pydantic v2), `service.py`, `models.py`, `repository.py`.

---

## 3. Cấu trúc Chuẩn Frontend (Feature-Sliced SPA)

Tách biệt 3 tầng: **`app/`** (khung vỏ & routing), **`shared/`** (UI & helper dùng chung), **`engines/`** (xử lý nặng thuần client như DOCX/PDF/Excel nếu có) và **`features/`** (khớp 1-1 với Backend):

```text
<project>-frontend/
├── package.json
├── vite.config.ts
├── tsconfig.json                    # Bật strict: true
├── Dockerfile
├── nginx.conf                       # try_files cho SPA routing
└── src/
    ├── main.tsx
    ├── app/                         # Khung ứng dụng, Router, QueryClient, AppShell
    │   ├── App.tsx
    │   ├── router.tsx
    │   └── layouts/                 # Sidebar, Header, CommandPalette (Ctrl+K)
    ├── shared/                      # Không phụ thuộc vào features/
    │   ├── api/                     # httpClient (interceptors, auth refresh, error toast)
    │   ├── components/              # ui/ (shadcn/ui), DataTable, FileUploader
    │   └── utils/                   # format tiền/ngày, validate, helper chuỗi
    ├── engines/                     # (Tùy chọn) Bộ xử lý thuần client (DOCX, PDF, Calc)
    └── features/                    # Mỗi module nghiệp vụ là 1 thư mục độc lập
        └── <feature>/
            ├── api/                 # API calls & TanStack Query hooks (useXxxQuery)
            ├── components/          # Component chỉ dùng trong feature này
            ├── pages/               # Page components gắn vào router
            └── types.ts             # Request/Response types & Zod schemas
```

**Quy tắc phụ thuộc Frontend:** `app/` → `features/` → `shared/` & `engines/`. Các thư mục trong `features/` **không** import chéo component nội bộ của nhau; nếu cần dùng chung thì đưa xuống `shared/`.

---

## 4. Quy trình Áp dụng Khi Người Dùng Yêu Cầu

1. **Xác định Stack & Danh sách Module:** Chốt ngôn ngữ BE/FE, hạ tầng (DB, MinIO/S3, Cache) và liệt kê các module nghiệp vụ cốt lõi.
2. **Vẽ Cây Thư Mục Mục Tiêu:** Áp dụng mẫu mục 2 & 3; module nào nhỏ (1 controller + 1 service) có thể giữ phẳng hoặc tách sẵn sub-package nếu dự kiến mở rộng.
3. **Kiểm tra Ranh giới (Boundary Checklist):**
   - [ ] Không có module nào import/inject `Repository` của module khác.
   - [ ] Controller chỉ dùng `Request/Response DTO`, không trả trực tiếp `Entity`.
   - [ ] Logic hạ tầng (`MinIO`, `JWT`, `Exception`, `ApiResponse`) nằm gọn trong `common/` hoặc `shared/`.
   - [ ] Tác vụ chéo như `Audit Log` đi qua Event nội bộ thay vì phụ thuộc vòng (circular dependency).
4. **Scaffold / Refactor theo từng bước:** Tạo khung thư mục, file cấu hình (`pom.xml`/`package.json`, `docker-compose.yml`, migrations) và kiểm tra compile/build sạch.
