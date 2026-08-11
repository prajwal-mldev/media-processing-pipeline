
# Intelligent Media Processing Pipeline

A resilient, asynchronous media processing backend designed for scalability and fault tolerance. Built natively with FastAPI, PostgreSQL, and Celery Queue processing.

## 1. Analysis Pipeline Structure

Images parsed by the Celery Queue undergo an explicit pipelined extraction via `app/services/analyze/__init__.py`. Individual "analysis" files operate independently utilizing an `Analyzer` architecture pattern.

1. **Dimensions Analyzer**: Validates pixel counts against an absolute 10x10 integrity threshold to prevent corrupted image uploads or microscopic blocks.
2. **Blur Detection**: OpenCV explicitly transforms imagery into 8-bit gray scales and tests `cv2.Laplacian(img).var()` gradients to measure structural sharpness.
3. **Brightness / Low Light**: OpenCV slices HSV color spaces explicitly to calculate Mean `V(alue)` limits.
4. **Duplicate Detection**: `imagehash` calculates `dHash`, yielding a visual perceptual string to calculate Hamming Distance mappings.
5. **OCR Analyzer**: Extracts bounded text via `pytesseract`.
6. **Plate Validator**: Extracts the OCR logic mapping into standard Indian Regulation String limits using string replacements and RegEx.

## 2. Thresholds and Engineering Choices

The following limits dictate the heuristic thresholds found in `app/core/config.py`:
- `BLUR_THRESHOLD: 100.0` - A standard Laplacian baseline isolating heavy Gaussian blurring.
- `BRIGHTNESS_THRESHOLD: 50.0` - HSV limits. A value under 50 is visibly hard to discern detail.
- `PHASH_SIMILARITY_THRESHOLD: 10` - The Hamming Distance maximum between two 64-bit dHashes before classifying them as "Visually Distinct".
- `OCR_CONFIDENCE_THRESHOLD: 60.0` - Base threshold. Note: Pure PyTesseract strings lack inline confidence margins without data frame extractions, so it is heuristic mapped here.

## 3. pHash Methodology vs SHA-256

- **SHA-256**: Calculated synchronously upon File Upload boundaries (`app/api/endpoints.py`). Completely aborts exact-match duplicates before touching Celery limits.
- **dHash (pHash)**: Executed deeply inside the Async Worker Node evaluating `imagehash.dhash()`. We compare historical hashes linearly ($O(N)$) against the `Image` PostgreSQL table by calculating strict Hamming Distance constraints across all previous images.

> **Why O(N) Comparison?**  
> We maintain a linear $O(N)$ comparison intentionally because it is perfectly acceptable for the expected scale of this assignment. Adding complicated similarity-search architectures (like `pg_similarity`, pgvector, or Milvus) is over-engineering at this stage and explicitly discouraged. If scale increases significantly, a dedicated perceptual hash index would be introduced to limit scanning overhead.

## 4. Confidence and Uncertainty Handling

Outputs like Plate Recognition and Perceptual similarity inherently contain margins of failure.
We do not treat `Plate Valid = True` to imply the vehicle inherently exists on a police database. Standardized uncertainties are baked into the `confidence` attributes natively across the schema.

## 5. Partial Failure Behavior and Result Schema

If an individual dependency crashes (e.g., Tesseract is not installed on the system node), the outer pipeline catches the exception via independent try blocks. The surrounding image analysis does not collapse.
The Celery Status safely maps to `COMPLETED`, but within the JSON schema `checks.ocr.status` assumes `error` while the rest operate normally! `FAILED` is exclusively reserved for unrecoverable I/O worker crashes.

**Example Response Scheme (`AnalysisResult`)**:
```json
{
  "summary": {
    "passed": false,
    "risk_level": "medium",
    "issues_detected": 1
  },
  "checks": {
    "blur": {
      "status": "warning",
      "score": 45.3,
      "threshold": 100.0,
      "confidence": 0.22
    },
    ...
  }
}
```

## 6. Risk-Level Rules

Deterministic logic strictly defined inside `run_analysis_pipeline`:
- **LOW**: Clean bill of health. No exceptions across thresholds. `passed = true`
- **MEDIUM**: Warned limits breached in either Blur or Brightness algorithms.
- **HIGH**: Strict Visual Duplicate triggered (`True`) across pHash, or Plate Validator explicit mismatch.

## 7. Known Limitations & AI Implementation Issues Captured

> Note: AI natively attempted to test Tesseract OCR Missing Dependencies utilizing `TesseractNotFoundError` directly bounded across mock objects `(AssertionError: 'error' == 'completed')`. The internal test pipeline exception was incorrectly mapped by python MagicMocks swallowing the internal library exceptions resulting in phantom `completed` statuses on broken nodes. Replaced with explicit outer `Exception` test injections to stabilize validation logics.

- pHash DB indexing currently operates as an O(N) loop natively via Alembic mappings. Production variants usually scale using `pg_similarity` indices directly in Postgres.

## 8. API Resiliency & Production Hardening (Phase 4 Updates)

The pipeline has been hardened to meet production deployment standards:

- **Strict Schema Enforcement**: All endpoints exchange data using `Pydantic` schema validations, preventing obscure 500 server crashes from malformed data.
- **Global Exception Handling**: Utilizing a centralized `global_exception_handler` and `APIException` models ensures exceptions never reveal internal stack traces. A generic `ErrorResponse` model wraps missing boundaries.
- **Memory Security (OOM Prevention)**: Large media uploads operate natively via explicit stream validation within `app/services/storage.py`. A strict 10MB chunked threshold prevents denial of service/OOM crash loops and cleans up orphaned dummy files automatically.
- **Microservice Correlators**: Extended FastAPI HTTP protocols by appending `X-Request-ID` middleware metrics across the lifecycle routing logs.
- **Observability Readiness**: Specialized `/health` and `/readiness` checks actively ping PostgreSQL contexts gracefully, returning `degraded` behaviors rather than absolute disconnects if the infrastructure stutters. 
- **Idempotency**: The internal Celery processor natively mitigates worker node `IntegrityError` collisions by strictly mapping `AnalysisResult.image_id` with a `unique=True` relationship preventing ghost processes over dual-execution.
=======
# media-processing-pipeline
Asynchronous image processing and analysis pipeline built with FastAPI, PostgreSQL, Redis, Celery, OpenCV, pHash, and OCR.
