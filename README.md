# swingft-dataset

Swift 프로젝트를 크롤링하여 주석이 제거된 소스코드 데이터셋을 생성하는 파이프라인

## 프로젝트 구조

```
swingft-dataset/
├── README.md
├── requirements.txt
├── .gitignore
├── config/
│   └── repos.json              # 크롤링할 레포 목록
├── src/
│   ├── __init__.py
│   ├── comment_remover.py      # Swift 주석 제거 로직
│   ├── crawler.py              # GitHub 레포 클론 및 Swift 파일 추출
│   ├── processor.py            # 주석 제거 및 파일 크기 필터링
│   └── cleaner.py              # 임시 디렉토리 정리
├── scripts/
│   └── run_pipeline.py         # 전체 파이프라인 실행
├── raw/                        # 클론된 원본 레포 (임시, gitignored)
├── extracted/                  # Swift 파일만 추출 (임시, gitignored)
├── processed/                  # 중간 처리 파일 (임시, gitignored)
└── dataset/                    # 최종 데이터셋 (gitignored)
    └── metadata.json           # 데이터셋 통계
```

## 설치

```bash
# 가상환경 생성 (권장)
python3 -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# 의존성 설치
pip install -r requirements.txt
```

## 사용법

### 1. 레포지토리 목록 설정

`config/repos.json` 파일에 크롤링할 GitHub 레포지토리 URL을 추가하세요:

```json
{
  "repositories": [
    "https://github.com/Alamofire/Alamofire",
    "https://github.com/SwiftyJSON/SwiftyJSON",
    ...
  ]
}
```

### 2. 전체 파이프라인 실행

```bash
python scripts/run_pipeline.py
```

파이프라인은 다음 단계를 자동으로 수행합니다:

1. **크롤링**: GitHub 레포 클론 → Swift 파일 추출 → 원본 삭제
2. **처리**: 주석 제거 → 크기 필터링 (50KB 이하만 유지)
3. **정리**: 임시 디렉토리 삭제 → 메타데이터 저장

### 3. 개별 모듈 사용

#### 크롤러만 실행

```python
from src.crawler import SwiftRepoCrawler

crawler = SwiftRepoCrawler()
crawler.process_repo("https://github.com/SwiftyJSON/SwiftyJSON")
```

#### 프로세서만 실행

```python
from src.processor import SwiftProcessor

processor = SwiftProcessor(max_size_kb=50)
stats = processor.process_all_repos()
processor.save_metadata(stats)
```

#### 임시 파일 정리

```python
from src.cleaner import DatasetCleaner

# 디스크 사용량 확인
DatasetCleaner.show_disk_usage()

# 임시 디렉토리 정리
DatasetCleaner.cleanup_all()
```

## 주요 기능

### 주석 제거

`src/comment_remover.py`는 다음을 처리합니다:

- 단일 라인 주석 (`//`)
- 멀티 라인 주석 (`/* */`)
- 중첩된 주석
- 문자열 내부의 주석 구문 (보존)
- 문자열 보간 (`\(...)`) 내부의 주석
- 원시 문자열 (`#"..."#`)
- 확장 정규식 (`#/ ... /#`) 내부의 주석

### 크기 필터링

기본적으로 **50KB 이하**의 파일만 최종 데이터셋에 포함됩니다.

크기 제한은 `scripts/run_pipeline.py`에서 수정 가능:

```python
MAX_SIZE_KB = 50  # 원하는 크기로 변경
```

## 출력

### 최종 데이터셋

```
dataset/
├── Alamofire/
│   ├── Source/
│   │   └── ... .swift files
├── SwiftyJSON/
│   └── ... .swift files
└── metadata.json
```

### 메타데이터 구조

```json
{
  "summary": {
    "total_repos": 14,
    "total_files": 1234,
    "total_success": 1100,
    "total_dropped": 100,
    "total_failed": 34,
    "total_size_bytes": 12345678
  },
  "repositories": {
    "Alamofire": {
      "total": 150,
      "success": 140,
      "dropped_size": 8,
      "failed": 2,
      "total_size_bytes": 1234567,
      "avg_size_bytes": 8818,
      "files": [...]
    },
    ...
  }
}
```

## 주의사항

- `raw/`, `extracted/`, `processed/` 디렉토리는 `.gitignore`에 포함되어 Git에 추적되지 않습니다
- 대용량 레포 크롤링 시 디스크 공간 확인 필요
- GitHub API rate limit에 주의 (인증 없이 시간당 60회)

## 라이선스

MIT License

## 기여

이슈 및 PR 환영합니다!