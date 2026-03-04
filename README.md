# Pixel Macro Studio (Python)

이미지 인식 기반 매크로를 만들기 위한 데스크톱 앱 MVP입니다.

## 현재 구현 상태 (중요)
- ✅ `tkinter` 기반 데스크톱 UI가 이미 구현되어 있습니다.
- ✅ 스크린샷 캡처, 이미지 불러오기, 픽셀 선택/라벨링, RGB 표시, 돋보기(확대), 유사 색상 마스크 기능이 동작합니다.
- ✅ 스크립트 액션/분기 및 저장/불러오기가 포함되어 있습니다.
- ⚠️ 실제 키보드 입력 전송은 현재 `print` 기반 더미(`send_hotkey`)이므로, 실사용 시 `pynput`/`pyautogui` 등으로 교체가 필요합니다.

## 핵심 기능
- 스크린샷 캡처 후 지정 폴더 저장
- 캡처 이미지 불러오기 + 영역 라벨링
- RGB 픽셀 정보/돋보기(확대 보기)
- 색상 유사도(%) 기준으로 비슷한 픽셀 영역 선택
- 타이머 기반 액션(단축키 전송) 설정
- 스크립트 저장/불러오기/편집
- 스크립트 노드 간 분기(조건 변수 기반) + 전환 정책(pause/replace)

## Windows 11 빠른 시작
### 1) Python 설치
- Python 3.10+ 설치 (권장 3.11)
- 설치 시 **Add Python to PATH** 체크

### 2) 프로젝트 다운로드
```powershell
git clone <YOUR_REPO_URL>
cd Project1
```

### 3) 가상환경 생성/활성화
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

> 만약 PowerShell 실행 정책 에러가 나면(최초 1회):
```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

### 4) 의존성 설치
```powershell
pip install -r requirements.txt
```

### 5) 실행
```powershell
python -m app.main
```

## 사용 방법 (테스트용)
1. 앱 실행 후 **스크린샷 캡처** 버튼을 누르면 `screenshots/` 폴더에 이미지가 저장됩니다.
2. **이미지 불러오기**로 기존 PNG/JPG를 선택할 수 있습니다.
3. 캔버스에서 마우스를 움직이면 현재 픽셀의 `(x, y, rgb)`가 표시됩니다.
4. 캔버스를 클릭하면 라벨이 추가되고 허용 오차(%)가 함께 저장됩니다.
5. **유사 영역 마스크**를 누르면 마지막 라벨 색상 기준으로 비슷한 픽셀을 하이라이트합니다.
6. **액션 추가 / 분기 추가 / 스크립트 저장/불러오기**로 런타임 구성을 테스트할 수 있습니다.

## 테스트
```bash
pytest -q
```

## 주의
- 이 프로젝트는 학습/개인 자동화 목적의 MVP 예시입니다.
- 게임/서비스 이용약관 위반 가능성이 있으므로 실제 사용 전 정책을 반드시 확인하세요.
