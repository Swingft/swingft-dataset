#!/usr/bin/env python3
"""
swingft-dataset 파이프라인 실행 스크립트

전체 프로세스:
1. GitHub 레포 클론
2. Swift 파일 추출
3. 원본 레포 삭제
4. 주석 제거 및 크기 필터링 (50KB 이하만 유지)
5. extracted/ 디렉토리 삭제
6. 메타데이터 저장
"""

import json
import sys
from pathlib import Path

# 프로젝트 루트 디렉토리를 path에 추가
project_root = Path(__file__).parent.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# src 모듈 import
from src.crawler import SwiftRepoCrawler
from src.processor import SwiftProcessor
from src.cleaner import DatasetCleaner


def load_repos(config_file: str = "config/repos.json") -> list:
    """
    config/repos.json에서 레포지토리 목록 로드

    Args:
        config_file: 설정 파일 경로

    Returns:
        레포지토리 URL 리스트
    """
    # 프로젝트 루트 기준으로 경로 설정
    config_path = project_root / config_file

    if not config_path.exists():
        print(f"❌ 설정 파일을 찾을 수 없음: {config_path}")
        print("기본 레포 목록을 사용합니다...")
        return [
            "https://github.com/Alamofire/Alamofire",
            "https://github.com/SwiftyJSON/SwiftyJSON",
        ]

    with open(config_path, 'r', encoding='utf-8') as f:
        config = json.load(f)

    return config.get('repositories', [])


def main():
    print("\n" + "=" * 70)
    print("swingft-dataset 파이프라인 시작")
    print("=" * 70)

    # 설정
    MAX_SIZE_KB = 50

    # 레포 목록 로드
    repos = load_repos()

    if not repos:
        print("❌ 처리할 레포지토리가 없습니다.")
        return

    print(f"\n처리할 레포지토리: {len(repos)}개")
    for i, repo in enumerate(repos, 1):
        print(f"  {i}. {repo}")

    # 사용자 확인
    print(f"\n최대 파일 크기: {MAX_SIZE_KB} KB")
    response = input("\n계속하시겠습니까? (y/N): ")
    if response.lower() != 'y':
        print("취소됨")
        return

    # 1. 크롤링 단계
    print("\n" + "=" * 70)
    print("STEP 1: 레포지토리 크롤링")
    print("=" * 70)

    crawler = SwiftRepoCrawler()

    for i, repo_url in enumerate(repos, 1):
        print(f"\n[{i}/{len(repos)}] {repo_url}")
        print("-" * 70)

        # 클론
        repo_dir = crawler.clone_repo(repo_url)
        if not repo_dir:
            print(f"⚠️  스킵: {repo_url}")
            continue

        # Swift 파일 추출
        extracted_count = len(crawler.extract_swift_files(repo_dir))

        # 원본 삭제
        crawler.cleanup_raw(repo_dir)

        print(f"✓ 완료: {extracted_count}개 파일 추출됨")

    # 2. 주석 제거 및 필터링 단계
    print("\n" + "=" * 70)
    print("STEP 2: 주석 제거 및 크기 필터링")
    print("=" * 70)

    processor = SwiftProcessor(
        extracted_dir="extracted",
        dataset_dir="dataset",
        max_size_kb=MAX_SIZE_KB
    )
    all_stats = processor.process_all_repos()

    # 3. 메타데이터 저장
    print("\n" + "=" * 70)
    print("STEP 3: 메타데이터 저장")
    print("=" * 70)

    if all_stats:
        processor.save_metadata(all_stats)
    else:
        print("⚠️  처리된 파일이 없어 메타데이터를 생성하지 않았습니다.")

    # 4. extracted/ 디렉토리 정리
    print("\n" + "=" * 70)
    print("STEP 4: 임시 디렉토리 정리")
    print("=" * 70)

    DatasetCleaner.cleanup_extracted(confirm=False)

    # 5. 최종 결과
    print("\n" + "=" * 70)
    print("✅ 전체 파이프라인 완료!")
    print("=" * 70)

    # 디스크 사용량 표시
    DatasetCleaner.show_disk_usage()

    print("\n최종 데이터셋 위치: ./dataset/")
    print("메타데이터 파일: ./dataset/metadata.json")
    print()


if __name__ == '__main__':
    try:
        main()
    except KeyboardInterrupt:
        print("\n\n중단됨")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ 에러 발생: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)