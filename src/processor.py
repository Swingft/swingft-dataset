import json
from pathlib import Path
from typing import Tuple, Dict, List
from .comment_remover import SwiftCommentRemover


class SwiftProcessor:
    def __init__(self, extracted_dir: str = "extracted",
                 dataset_dir: str = "dataset",
                 max_size_kb: int = 50):
        """
        Swift 파일 프로세서 초기화

        Args:
            extracted_dir: Swift 파일이 추출된 디렉토리
            dataset_dir: 처리된 파일을 저장할 디렉토리
            max_size_kb: 최대 파일 크기 (KB)
        """
        self.extracted_dir = Path(extracted_dir)
        self.dataset_dir = Path(dataset_dir)
        self.max_size_bytes = max_size_kb * 1024
        self.remover = SwiftCommentRemover()
        self.dataset_dir.mkdir(exist_ok=True)

    def process_file(self, input_file: Path, output_file: Path) -> Tuple[bool, int]:
        """
        단일 Swift 파일 처리: 주석 제거 및 크기 체크

        Args:
            input_file: 입력 파일 경로
            output_file: 출력 파일 경로

        Returns:
            (처리 성공 여부, 파일 크기)
        """
        try:
            cleaned_code = self.remover.process_file(str(input_file))
            file_size = len(cleaned_code.encode('utf-8'))

            # 크기 제한 체크
            if file_size > self.max_size_bytes:
                return False, file_size

            # 파일 저장 (부모 디렉토리는 항상 dataset/)
            output_file.parent.mkdir(parents=True, exist_ok=True)
            with open(output_file, 'w', encoding='utf-8') as f:
                f.write(cleaned_code)

            return True, file_size

        except Exception as e:
            print(f"❌ 처리 실패: {input_file.name} - {e}")
            return False, 0

    def _generate_unique_filename(self, repo_name: str, original_path: Path, counter: int = 0) -> str:
        """
        중복되지 않는 고유한 파일명 생성

        Args:
            repo_name: 레포지토리 이름
            original_path: 원본 파일 경로
            counter: 중복 카운터

        Returns:
            고유한 파일명
        """
        # 원본 파일명에서 확장자 제거
        stem = original_path.stem

        if counter == 0:
            # 첫 시도: repo_filename.swift
            return f"{repo_name}_{stem}.swift"
        else:
            # 중복 시: repo_filename_1.swift, repo_filename_2.swift, ...
            return f"{repo_name}_{stem}_{counter}.swift"

    def process_repo(self, repo_name: str) -> Dict:
        """
        레포지토리 전체 처리 (flat 구조로 저장)

        Args:
            repo_name: 레포지토리 이름

        Returns:
            처리 통계 딕셔너리
        """
        repo_dir = self.extracted_dir / repo_name

        if not repo_dir.exists():
            print(f"⚠️  레포 디렉토리가 존재하지 않음: {repo_name}")
            return {
                'total': 0,
                'processed': 0,
                'dropped': 0,
                'failed': 0,
                'total_size': 0,
                'files': []
            }

        stats = {
            'total': 0,
            'processed': 0,
            'dropped': 0,
            'failed': 0,
            'total_size': 0,
            'files': []
        }

        swift_files = list(repo_dir.rglob('*.swift'))

        for swift_file in swift_files:
            stats['total'] += 1

            # flat 구조로 저장 (중복 방지)
            counter = 0
            while True:
                output_filename = self._generate_unique_filename(repo_name, swift_file, counter)
                output_file = self.dataset_dir / output_filename

                if not output_file.exists():
                    break
                counter += 1

            success, size = self.process_file(swift_file, output_file)

            if success:
                stats['processed'] += 1
                stats['total_size'] += size
                stats['files'].append({
                    'original_path': str(swift_file.relative_to(repo_dir)),
                    'output_filename': output_filename,
                    'size': size
                })
            elif size > 0:
                stats['dropped'] += 1
            else:
                stats['failed'] += 1

        print(f"✓ 처리 완료: {repo_name}")
        print(f"  - 전체: {stats['total']}, 성공: {stats['processed']}, "
              f"드랍: {stats['dropped']}, 실패: {stats['failed']}")

        return stats

    def process_all_repos(self) -> Dict[str, Dict]:
        """
        extracted/ 디렉토리의 모든 레포 처리

        Returns:
            전체 레포 통계 딕셔너리
        """
        if not self.extracted_dir.exists():
            print(f"❌ extracted 디렉토리가 존재하지 않음: {self.extracted_dir}")
            return {}

        all_stats = {}
        repo_dirs = [d for d in self.extracted_dir.iterdir() if d.is_dir()]

        if not repo_dirs:
            print("⚠️  처리할 레포가 없습니다.")
            return {}

        print(f"\n처리할 레포: {len(repo_dirs)}개")

        for i, repo_dir in enumerate(repo_dirs, 1):
            repo_name = repo_dir.name
            print(f"\n[{i}/{len(repo_dirs)}] {repo_name}")
            print("-" * 70)

            stats = self.process_repo(repo_name)
            all_stats[repo_name] = stats

        return all_stats

    def save_metadata(self, all_stats: Dict[str, Dict]):
        """
        메타데이터를 JSON 파일로 저장

        Args:
            all_stats: 전체 레포 통계
        """
        # 전체 통계 계산
        summary = {
            'total_repos': len(all_stats),
            'total_files': sum(stats['total'] for stats in all_stats.values()),
            'total_success': sum(stats['processed'] for stats in all_stats.values()),
            'total_dropped': sum(stats['dropped'] for stats in all_stats.values()),
            'total_failed': sum(stats['failed'] for stats in all_stats.values()),
            'total_size_bytes': sum(stats['total_size'] for stats in all_stats.values()),
        }

        # 레포별 상세 통계 계산
        repositories = {}
        for repo_name, stats in all_stats.items():
            avg_size = stats['total_size'] / stats['processed'] if stats['processed'] > 0 else 0
            repositories[repo_name] = {
                'total': stats['total'],
                'success': stats['processed'],
                'dropped_size': stats['dropped'],
                'failed': stats['failed'],
                'total_size_bytes': stats['total_size'],
                'avg_size_bytes': int(avg_size),
                'files': stats['files']
            }

        metadata = {
            'summary': summary,
            'repositories': repositories
        }

        metadata_path = self.dataset_dir / 'metadata.json'
        with open(metadata_path, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)

        print(f"\n✓ 메타데이터 저장: {metadata_path}")
        print(f"\n요약:")
        print(f"  - 레포: {summary['total_repos']}개")
        print(f"  - 전체 파일: {summary['total_files']}개")
        print(f"  - 성공: {summary['total_success']}개")
        print(f"  - 크기 초과: {summary['total_dropped']}개")
        print(f"  - 실패: {summary['total_failed']}개")
        print(f"  - 총 크기: {self._format_size(summary['total_size_bytes'])}")

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """바이트를 읽기 쉬운 형식으로 변환"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} TB"


if __name__ == '__main__':
    # 테스트
    processor = SwiftProcessor(max_size_kb=50)
    all_stats = processor.process_all_repos()
    if all_stats:
        processor.save_metadata(all_stats)