#!/usr/bin/env python3
"""
dataset/ 디렉토리의 Swift 파일들을 JSONL 또는 JSON 형식으로 변환

사용법:
    python scripts/convert_to_jsonl.py                    # JSONL 형식 (기본)
    python scripts/convert_to_jsonl.py --format json      # JSON 형식
    python scripts/convert_to_jsonl.py --output custom.jsonl
"""

import json
import sys
from pathlib import Path
from typing import List, Dict
import argparse


class DatasetConverter:
    def __init__(self, dataset_dir: str = "dataset"):
        """
        Args:
            dataset_dir: Swift 파일이 있는 디렉토리
        """
        self.dataset_dir = Path(dataset_dir)

    def load_swift_files(self) -> List[Dict[str, str]]:
        """
        dataset/ 디렉토리의 모든 Swift 파일 로드

        Returns:
            파일 정보 리스트 [{'filename': ..., 'code': ...}, ...]
        """
        if not self.dataset_dir.exists():
            raise FileNotFoundError(f"디렉토리를 찾을 수 없음: {self.dataset_dir}")

        swift_files = list(self.dataset_dir.glob('*.swift'))

        if not swift_files:
            raise ValueError(f"Swift 파일을 찾을 수 없음: {self.dataset_dir}")

        print(f"✓ {len(swift_files)}개의 Swift 파일 발견")

        data = []
        failed = 0

        for swift_file in swift_files:
            try:
                with open(swift_file, 'r', encoding='utf-8') as f:
                    code = f.read()

                # 레포 이름 추출 (파일명이 "Alamofire_Session.swift" 형식)
                parts = swift_file.stem.split('_', 1)
                repo_name = parts[0] if len(parts) > 0 else "unknown"
                original_name = parts[1] if len(parts) > 1 else swift_file.stem

                data.append({
                    'filename': swift_file.name,
                    'repo': repo_name,
                    'original_name': original_name,
                    'code': code,
                    'size': len(code.encode('utf-8'))
                })

            except Exception as e:
                print(f"⚠️  읽기 실패: {swift_file.name} - {e}")
                failed += 1

        print(f"✓ {len(data)}개 파일 로드 완료 (실패: {failed}개)")
        return data

    def save_as_jsonl(self, data: List[Dict], output_file: str = "dataset.jsonl"):
        """
        JSONL 형식으로 저장 (각 줄이 하나의 JSON 객체)

        Args:
            data: 파일 데이터 리스트
            output_file: 출력 파일명
        """
        output_path = Path(output_file)

        with open(output_path, 'w', encoding='utf-8') as f:
            for item in data:
                json_line = json.dumps(item, ensure_ascii=False)
                f.write(json_line + '\n')

        file_size = output_path.stat().st_size
        print(f"\n✓ JSONL 저장 완료: {output_path}")
        print(f"  - 항목 수: {len(data)}개")
        print(f"  - 파일 크기: {self._format_size(file_size)}")

    def save_as_json(self, data: List[Dict], output_file: str = "dataset.json"):
        """
        JSON 형식으로 저장 (전체가 하나의 배열)

        Args:
            data: 파일 데이터 리스트
            output_file: 출력 파일명
        """
        output_path = Path(output_file)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2, ensure_ascii=False)

        file_size = output_path.stat().st_size
        print(f"\n✓ JSON 저장 완료: {output_path}")
        print(f"  - 항목 수: {len(data)}개")
        print(f"  - 파일 크기: {self._format_size(file_size)}")

    def save_as_compact_json(self, data: List[Dict], output_file: str = "dataset_compact.json"):
        """
        압축된 JSON 형식으로 저장 (들여쓰기 없음)

        Args:
            data: 파일 데이터 리스트
            output_file: 출력 파일명
        """
        output_path = Path(output_file)

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, ensure_ascii=False, separators=(',', ':'))

        file_size = output_path.stat().st_size
        print(f"\n✓ 압축 JSON 저장 완료: {output_path}")
        print(f"  - 항목 수: {len(data)}개")
        print(f"  - 파일 크기: {self._format_size(file_size)}")

    def print_stats(self, data: List[Dict]):
        """데이터셋 통계 출력"""
        total_size = sum(item['size'] for item in data)
        avg_size = total_size / len(data) if data else 0

        # 레포별 카운트
        repo_counts = {}
        for item in data:
            repo = item['repo']
            repo_counts[repo] = repo_counts.get(repo, 0) + 1

        print("\n" + "=" * 70)
        print("데이터셋 통계")
        print("=" * 70)
        print(f"총 파일 수: {len(data)}개")
        print(f"총 크기: {self._format_size(total_size)}")
        print(f"평균 크기: {self._format_size(int(avg_size))}")
        print(f"\n레포별 분포:")
        for repo, count in sorted(repo_counts.items(), key=lambda x: x[1], reverse=True):
            print(f"  - {repo}: {count}개")
        print("=" * 70)

    @staticmethod
    def _format_size(size_bytes: int) -> str:
        """바이트를 읽기 쉬운 형식으로 변환"""
        for unit in ['B', 'KB', 'MB', 'GB']:
            if size_bytes < 1024.0:
                return f"{size_bytes:.2f} {unit}"
            size_bytes /= 1024.0
        return f"{size_bytes:.2f} TB"


def main():
    parser = argparse.ArgumentParser(
        description='Swift 데이터셋을 JSONL/JSON 형식으로 변환'
    )
    parser.add_argument(
        '--dataset-dir',
        default='dataset',
        help='Swift 파일이 있는 디렉토리 (기본값: dataset)'
    )
    parser.add_argument(
        '--output',
        default='dataset.jsonl',
        help='출력 파일명 (기본값: dataset.jsonl)'
    )
    parser.add_argument(
        '--format',
        choices=['jsonl', 'json', 'compact'],
        default='jsonl',
        help='출력 형식: jsonl(기본)/json/compact'
    )
    parser.add_argument(
        '--stats-only',
        action='store_true',
        help='통계만 출력하고 파일 생성 안 함'
    )

    args = parser.parse_args()

    try:
        # 데이터 로드
        converter = DatasetConverter(args.dataset_dir)
        data = converter.load_swift_files()

        # 통계 출력
        converter.print_stats(data)

        if args.stats_only:
            print("\n통계만 출력 (--stats-only)")
            return

        # 형식에 따라 저장
        if args.format == 'jsonl':
            converter.save_as_jsonl(data, args.output)
        elif args.format == 'json':
            converter.save_as_json(data, args.output)
        elif args.format == 'compact':
            converter.save_as_compact_json(data, args.output)

        print(f"\n✅ 변환 완료!")
        print(f"\nRunPod에 업로드할 파일: {args.output}")

    except Exception as e:
        print(f"\n❌ 에러 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()