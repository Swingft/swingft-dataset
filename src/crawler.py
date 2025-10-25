import subprocess
import shutil
import os
from pathlib import Path
from typing import List, Optional
from dotenv import load_dotenv


class SwiftRepoCrawler:
    """GitHub에서 Swift 프로젝트를 클론하고 Swift 파일만 추출하는 클래스"""

    def __init__(self, raw_dir: str = "raw", extracted_dir: str = "extracted", github_token: Optional[str] = None):
        self.raw_dir = Path(raw_dir)
        self.extracted_dir = Path(extracted_dir)
        self.raw_dir.mkdir(exist_ok=True)
        self.extracted_dir.mkdir(exist_ok=True)

        # GitHub 토큰 로드
        if github_token is None:
            load_dotenv()
            github_token = os.getenv('GITHUB_TOKEN')

        self.github_token = github_token

    def _get_authenticated_url(self, repo_url: str) -> str:
        """
        GitHub 토큰을 URL에 포함시켜 인증된 URL 생성

        Args:
            repo_url: 원본 GitHub URL

        Returns:
            인증 정보가 포함된 URL
        """
        if not self.github_token:
            return repo_url

        # https://github.com/user/repo.git 형식
        if repo_url.startswith('https://github.com/'):
            return repo_url.replace('https://github.com/', f'https://{self.github_token}@github.com/')

        return repo_url

    def clone_repo(self, repo_url: str, depth: int = 1) -> Optional[Path]:
        """
        GitHub 레포지토리 클론 (shallow clone으로 빠르게)

        Args:
            repo_url: GitHub 레포 URL (예: https://github.com/user/repo)
            depth: git clone depth (기본값 1 - 최신 커밋만)

        Returns:
            클론된 레포 디렉토리 Path, 실패 시 None
        """
        repo_name = repo_url.rstrip('/').split('/')[-1].replace('.git', '')
        target_dir = self.raw_dir / repo_name

        if target_dir.exists():
            print(f"⚠️  이미 존재함 (스킵): {repo_name}")
            return target_dir

        try:
            # 인증된 URL 사용
            auth_url = self._get_authenticated_url(repo_url)
            cmd = ['git', 'clone', '--depth', str(depth), auth_url, str(target_dir)]
            result = subprocess.run(cmd, check=True, capture_output=True, text=True)
            print(f"✓ 클론 완료: {repo_name}")
            return target_dir
        except subprocess.CalledProcessError as e:
            print(f"❌ 클론 실패: {repo_name}")
            print(f"   에러: {e.stderr}")
            return None
        except Exception as e:
            print(f"❌ 예상치 못한 에러: {repo_name} - {e}")
            return None

    def extract_swift_files(self, repo_dir: Path) -> List[Path]:
        """
        레포지토리에서 Swift 파일만 추출하여 extracted/ 디렉토리로 복사

        Args:
            repo_dir: 클론된 레포 디렉토리

        Returns:
            추출된 Swift 파일 경로 리스트
        """
        if not repo_dir.exists():
            print(f"❌ 디렉토리가 존재하지 않음: {repo_dir}")
            return []

        repo_name = repo_dir.name
        output_dir = self.extracted_dir / repo_name
        output_dir.mkdir(exist_ok=True)

        # .swift 파일 찾기
        swift_files = list(repo_dir.rglob('*.swift'))

        if not swift_files:
            print(f"⚠️  Swift 파일을 찾을 수 없음: {repo_name}")
            return []

        # 파일 복사
        extracted_files = []
        for swift_file in swift_files:
            try:
                relative_path = swift_file.relative_to(repo_dir)
                output_file = output_dir / relative_path
                output_file.parent.mkdir(parents=True, exist_ok=True)
                shutil.copy2(swift_file, output_file)
                extracted_files.append(output_file)
            except Exception as e:
                print(f"⚠️  파일 복사 실패: {swift_file.name} - {e}")

        print(f"✓ Swift 파일 추출: {repo_name} ({len(extracted_files)}개)")
        return extracted_files

    def cleanup_raw(self, repo_dir: Path):
        """
        원본 레포 디렉토리 삭제

        Args:
            repo_dir: 삭제할 레포 디렉토리
        """
        if not repo_dir.exists():
            return

        try:
            shutil.rmtree(repo_dir)
            print(f"✓ 원본 삭제: {repo_dir.name}")
        except Exception as e:
            print(f"❌ 삭제 실패: {repo_dir.name} - {e}")

    def process_repo(self, repo_url: str, cleanup_after: bool = True) -> int:
        """
        레포 클론 → Swift 파일 추출 → 원본 삭제까지 전체 프로세스

        Args:
            repo_url: GitHub 레포 URL
            cleanup_after: 처리 후 원본 레포 삭제 여부

        Returns:
            추출된 Swift 파일 개수
        """
        repo_dir = self.clone_repo(repo_url)
        if not repo_dir:
            return 0

        extracted_files = self.extract_swift_files(repo_dir)

        if cleanup_after:
            self.cleanup_raw(repo_dir)

        return len(extracted_files)


if __name__ == '__main__':
    # 테스트
    crawler = SwiftRepoCrawler()
    test_repo = "https://github.com/SwiftyJSON/SwiftyJSON"
    count = crawler.process_repo(test_repo)
    print(f"\n처리 완료: {count}개 파일 추출됨")