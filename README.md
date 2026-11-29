# PDF 구조 추출기

![PDF 지면에 인쇄된 표가 종이에서 분리되어 행과 열이 보이는 시트로 펼쳐지는 모습](docs/figures/pdf-to-table.webp)

한국어 PDF에서 본문과 표를 꺼내는 로컬 Streamlit 앱입니다. 자동 모드는 먼저 `pdf-inspector`로 문서를 읽고, 표나 다단 편집 등 복잡한 구조가 있으면 OpenDataLoader PDF로 분석합니다. 디지털 문서는 기본 설치로 처리하고, 스캔 문서에는 한국어 OCR을 추가할 수 있습니다.

[빠른 시작](#빠른-시작) · [합성 예제 PDF](pdf/sample_korean_table.pdf) · [사용자 안내서 PDF](output/pdf/user-manual.pdf)

앱을 열면 샘플 목록에서 **sample_korean_table.pdf**를 고르고 **PDF 분석 시작**을 누르세요. **표** 탭에서 인식된 행과 열을 원본과 대조한 뒤, 원하는 표만 CSV로 받거나 **모든 표 Excel**로 한꺼번에 저장할 수 있습니다.

## 주요 기능

- **자동 (권장)**: 단순 텍스트 PDF는 빠르게 반환하고 복잡한 문서만 구조 분석합니다.
- **초고속**: `pdf-inspector`만 사용하며 Markdown 표를 CSV로 변환합니다.
- **구조 우선**: OpenDataLoader의 JSON, 좌표, 행·열 기반 표를 생성합니다.
- 표를 CSV 또는 Excel로, 전체 결과를 ZIP으로 내려받을 수 있습니다.
- PDF와 결과는 기본 설정에서 PC 밖으로 전송하지 않습니다.

## 빠른 시작

Git, Java 17 이상, [uv](https://docs.astral.sh/uv/)가 한 번 설치되어 있어야 합니다.
Python 3.12 환경과 Python 패키지는 `uv sync`가 준비합니다.

```text
git clone https://github.com/thuygom/facdori_pdf.git
cd facdori_pdf
uv sync
```

Windows PowerShell:

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\run.ps1
```

macOS 또는 Linux:

```sh
./scripts/run.sh
```

브라우저에서 <http://localhost:8501>을 엽니다.

업데이트할 때도 다음 두 명령이면 됩니다.

```text
git pull
uv sync
```

## 최초 필수 프로그램 설치

### Windows

PowerShell에서 실행한 뒤 새 PowerShell을 엽니다.

```powershell
winget install -e --id Git.Git
winget install -e --id EclipseAdoptium.Temurin.17.JDK
winget install -e --id astral-sh.uv
```

### macOS

```sh
brew install git uv openjdk@17
```

`java -version`이 인식되지 않으면 Homebrew가 출력한 PATH 안내를 적용합니다.

### Ubuntu 또는 Debian

```sh
sudo apt-get update
sudo apt-get install -y git curl openjdk-17-jre
curl -LsSf https://astral.sh/uv/install.sh | sh
```

설치 후 새 터미널을 열고 아래를 확인합니다.

```text
uv --version
java -version
```

## 설치 보조 스크립트

`uv sync`를 직접 실행하는 대신 운영체제별 스크립트를 사용해도 됩니다.

```powershell
powershell -ExecutionPolicy Bypass -File .\scripts\setup.ps1
```

```sh
./scripts/setup.sh
```

## 공개용 예제

`pdf/sample_korean_table.pdf`는 이 프로젝트에서 직접 만든 합성 문서입니다.
가상 회사, 가상 인물, 가상 구매 내역만 포함하며 공개 테스트에 사용할 수 있습니다.
논문이나 실제 회사 문서는 저장소에 포함하지 않습니다.

`.gitignore`는 `pdf/` 아래에서 이 합성 예제 하나만 추적하도록 설정되어 있습니다.
개인 PDF를 해당 폴더에 넣어 테스트해도 실수로 Git에 추가되지 않습니다.

## 한국어 스캔 PDF와 복잡한 표

디지털 한국어 PDF는 기본 설치로 처리됩니다. 이미지로 스캔된 한국어 PDF는
OpenDataLoader Hybrid와 한국어 OCR 모델이 필요합니다. 최초 모델 다운로드에
약 1~2GB의 공간과 추가 메모리가 필요할 수 있습니다.

Windows:

```powershell
uv sync --extra hybrid
powershell -ExecutionPolicy Bypass -File .\scripts\start-hybrid-ocr.ps1
```

macOS 또는 Linux:

```sh
uv sync --extra hybrid
./scripts/start-hybrid-ocr.sh
```

그다음 앱에서 **Hybrid 백엔드 사용**을 켭니다. 기본 파싱과 CPU OCR에는 GPU가
필요하지 않습니다. 지원되는 PyTorch GPU 환경을 별도로 구성하면 Hybrid OCR을
가속할 수 있지만 이 저장소는 CUDA를 필수로 요구하지 않습니다.

## 테스트

```text
uv run pytest
```

## Docker

일반 디지털 PDF:

```text
docker compose up --build
```

한국어 OCR 서버 포함:

```text
docker compose --profile ocr up --build
```

두 방식 모두 <http://localhost:8501>에서 접속합니다.

## 사용자 안내서

회사 사용자에게 전달할 수 있는 PDF 안내서는
[`output/pdf/user-manual.pdf`](output/pdf/user-manual.pdf)에 있습니다.
편집 가능한 LaTeX 원본은 [`docs/user-manual.tex`](docs/user-manual.tex)입니다.
