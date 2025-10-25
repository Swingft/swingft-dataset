import shutil
from pathlib import Path


class DatasetCleaner:
    @staticmethod
    def cleanup_extracted(extracted_dir: str = "extracted", confirm: bool = True):
        """extracted/ 디렉토리 전체 삭제"""
        path = Path(extracted_dir)
        if not path.exists():
            print(f"⚠️  디렉토리가 존재하지 않음: {extracted_dir}")
            return

        if confirm:
            response = input(f"'{extracted_dir}' 디렉토리를 삭제하시겠습니까? (y/N): ")
            if response.lower() != 'y':
                print("취소됨")
                return

        try:
            shutil.rmtree(path)
            print(f"✓ 삭제 완료: {extracted_dir}")
        except Exception as e:
            print(f"❌ 삭제 실패: {extracted_dir} - {e}")

    @staticmethod
    def cleanup_raw(raw_dir: str = "raw", confirm: bool = True):
        """raw/ 디렉토리 전체 삭제"""
        path = Path(raw_dir)
        if not path.exists():
            print(f"⚠️  디렉토리가 존재하지 않음: {raw_dir}")
            return

        if confirm:
            response = input(f"'{raw_dir}' 디렉토리를 삭제하시겠습니까? (y/N): ")
            if response.lower() != 'y':
                print("취소됨")
                return

        try:
            shutil.rmtree(path)
            print(f"✓ 삭제 완료: {raw_dir}")
        except Exception as e:
            print(f"❌ 삭제 실패: {raw_dir} - {e}")

    @staticmethod
    def cleanup_processed(processed_dir: str = "processed", confirm: bool = True):
        """processed/ 디렉토리 전체 삭제"""
        path = Path(processed_dir)
        if not path.exists():
            print(f"⚠️  디렉토리가 존재하지 않음: {processed_dir}")
            return

        if confirm:
            response = input(f"'{processed_dir}' 디렉토리를 삭제하시겠습니까? (y/N): ")
            if response.lower() != 'y':
                print("취소됨")
                return

        try:
            shutil.rmtree(path)
            print(f"✓ 삭제 완료: {processed_dir}")
        except Exception as e:
            print(f"❌ 삭제 실패: {processed_dir} - {e}")

    @staticmethod
    def cleanup_all(confirm: bool = True):
        """모든 임시 디렉토리 삭제"""
        print("\n모든 임시 디렉토리를 삭제합니다.")
        if confirm:
            response = input("계속하시겠습니까? (y/N): ")
            if response.lower() != 'y':
                print("취소됨")
                return

        DatasetCleaner.cleanup_raw(confirm=False)
        DatasetCleaner.cleanup_extracted(confirm=False)
        DatasetCleaner.cleanup_processed(confirm=False)

    @staticmethod
    def show_disk_usage():
        """각 디렉토리의 디스크 사용량 표시"""
        dirs = ["raw", "extracted", "processed", "dataset"]

        print("\n" + "=" * 70)
        print("디스크 사용량")
        print("=" * 70)

        total_size = 0
        for dir_name in dirs:
            path = Path(dir_name)
            if not path.exists():
                size_str = "없음"
            else:
                size = DatasetCleaner._get_dir_size(path)
                total_size += size
                size_str = DatasetCleaner._format_size(size)

            print(f"{dir_name:15s}: {size_str:>15s}")

        print("-" * 70)
        print(f"{'총합':15s}: {DatasetCleaner._format_size(total_size):>15s}")
        print("=" * 70)

    @staticmethod
    def _get_dir_size(path: Path) -> int:
        """디렉토리의 총 크기를 바이트 단위로 반환"""
        total = 0
        try:
            for item in path.rglob('*'):
                if item.is_file():
                    total += item.stat().st_size
        except Exception as e:
            print(f"⚠️  크기 계산 실패: {path} - {e}")
        return total

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """바이트를 읽기 쉬운 형식으로 변환"""
        for unit in ['B', 'KB', 'MB', 'GB', 'TB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} PB"