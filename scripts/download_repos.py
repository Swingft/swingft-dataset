#!/usr/bin/env python3
"""
GitHub API를 사용하여 Swift 레포지토리를 검색하고 다운로드하는 스크립트
"""

import os
import json
from pathlib import Path
from typing import List, Dict, Optional
from github import Github, GithubException
from dotenv import load_dotenv
from tqdm import tqdm


class GitHubRepoDownloader:
    """GitHub API를 사용하여 Swift 레포지토리를 검색하고 다운로드"""

    def __init__(self, token: Optional[str] = None):
        """
        Args:
            token: GitHub Personal Access Token (없으면 .env에서 로드)
        """
        if token is None:
            load_dotenv()
            token = os.getenv('GITHUB_TOKEN')

        if not token:
            raise ValueError(
                "GitHub token이 필요합니다.\n"
                ".env 파일에 GITHUB_TOKEN을 설정하거나 token 파라미터를 전달하세요.\n"
                "토큰 발급: https://github.com/settings/tokens"
            )

        self.gh = Github(token)
        self.user = self.gh.get_user()

        # Rate limit 확인
        rate_limit = self.gh.get_rate_limit()
        print(f"✓ GitHub API 인증 완료: {self.user.login}")
        print(f"  남은 요청: {rate_limit.core.remaining}/{rate_limit.core.limit}")
        print(f"  리셋 시간: {rate_limit.core.reset.strftime('%Y-%m-%d %H:%M:%S')}")

    def search_swift_repos(
            self,
            min_stars: int = 100,
            max_results: int = 100,
            sort: str = 'stars',
            language: str = 'swift'
    ) -> List[Dict[str, str]]:
        """
        GitHub에서 Swift 레포지토리 검색

        Args:
            min_stars: 최소 star 개수
            max_results: 검색 결과 최대 개수
            sort: 정렬 기준 (stars, forks, updated)
            language: 프로그래밍 언어

        Returns:
            레포지토리 정보 리스트 [{'name': ..., 'url': ..., 'stars': ...}, ...]
        """
        query = f"language:{language} stars:>={min_stars}"

        print(f"\n검색 조건: {query}")
        print(f"정렬: {sort}, 최대: {max_results}개\n")

        repos = []

        try:
            search_results = self.gh.search_repositories(
                query=query,
                sort=sort,
                order='desc'
            )

            total = min(search_results.totalCount, max_results)
            print(f"검색된 레포: {search_results.totalCount}개 (최대 {total}개 수집)")

            with tqdm(total=total, desc="레포 정보 수집") as pbar:
                for repo in search_results[:max_results]:
                    repos.append({
                        'name': repo.full_name,
                        'url': repo.clone_url,
                        'stars': repo.stargazers_count,
                        'forks': repo.forks_count,
                        'description': repo.description or '',
                        'updated_at': repo.updated_at.isoformat()
                    })
                    pbar.update(1)

        except GithubException as e:
            print(f"❌ GitHub API 에러: {e}")
            return []

        return repos

    def save_repo_list(
            self,
            repos: List[Dict[str, str]],
            output_file: str = "config/repos.json"
    ):
        """
        검색한 레포지토리 목록을 JSON 파일로 저장

        Args:
            repos: 레포지토리 정보 리스트
            output_file: 출력 파일 경로
        """
        output_path = Path(output_file)
        output_path.parent.mkdir(parents=True, exist_ok=True)

        # 기존 repos.json 형식에 맞게 변환
        repo_urls = [repo['url'] for repo in repos]
        config = {
            'repositories': repo_urls
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(config, f, indent=2, ensure_ascii=False)

        # 상세 정보는 별도 파일로 저장
        detail_path = output_path.parent / "repos_detail.json"
        with open(detail_path, 'w', encoding='utf-8') as f:
            json.dump(repos, f, indent=2, ensure_ascii=False)

        print(f"\n✓ 레포 목록 저장: {output_path}")
        print(f"✓ 상세 정보 저장: {detail_path}")
        print(f"  총 {len(repos)}개 레포")

    def get_repo_info(self, repo_name: str) -> Optional[Dict]:
        """
        특정 레포지토리의 상세 정보 조회

        Args:
            repo_name: 레포지토리 이름 (예: 'Alamofire/Alamofire')

        Returns:
            레포지토리 정보 딕셔너리
        """
        try:
            repo = self.gh.get_repo(repo_name)
            return {
                'name': repo.full_name,
                'url': repo.clone_url,
                'stars': repo.stargazers_count,
                'forks': repo.forks_count,
                'size': repo.size,
                'language': repo.language,
                'description': repo.description,
                'topics': repo.get_topics(),
                'created_at': repo.created_at.isoformat(),
                'updated_at': repo.updated_at.isoformat(),
            }
        except GithubException as e:
            print(f"❌ 레포 정보 조회 실패: {repo_name} - {e}")
            return None

    def check_rate_limit(self):
        """현재 API rate limit 확인"""
        rate_limit = self.gh.get_rate_limit()
        core = rate_limit.core
        search = rate_limit.search

        print(f"\n=== GitHub API Rate Limit ===")
        print(f"Core API:")
        print(f"  사용: {core.limit - core.remaining}/{core.limit}")
        print(f"  남은 요청: {core.remaining}")
        print(f"  리셋 시간: {core.reset.strftime('%Y-%m-%d %H:%M:%S')}")
        print(f"\nSearch API:")
        print(f"  사용: {search.limit - search.remaining}/{search.limit}")
        print(f"  남은 요청: {search.remaining}")
        print(f"  리셋 시간: {search.reset.strftime('%Y-%m-%d %H:%M:%S')}")
        print("=" * 30)


def main():
    """메인 실행 함수"""
    import argparse

    parser = argparse.ArgumentParser(description='GitHub Swift 레포지토리 검색 및 다운로드')
    parser.add_argument(
        '--min-stars',
        type=int,
        default=100,
        help='최소 star 개수 (기본값: 100)'
    )
    parser.add_argument(
        '--max-results',
        type=int,
        default=100,
        help='최대 검색 결과 개수 (기본값: 100)'
    )
    parser.add_argument(
        '--sort',
        choices=['stars', 'forks', 'updated'],
        default='stars',
        help='정렬 기준 (기본값: stars)'
    )
    parser.add_argument(
        '--output',
        default='config/repos.json',
        help='출력 파일 경로 (기본값: config/repos.json)'
    )
    parser.add_argument(
        '--check-rate-limit',
        action='store_true',
        help='Rate limit만 확인하고 종료'
    )

    args = parser.parse_args()

    try:
        # GitHub API 초기화
        downloader = GitHubRepoDownloader()

        if args.check_rate_limit:
            downloader.check_rate_limit()
            return

        # Swift 레포 검색
        repos = downloader.search_swift_repos(
            min_stars=args.min_stars,
            max_results=args.max_results,
            sort=args.sort
        )

        if not repos:
            print("검색된 레포가 없습니다.")
            return

        # 결과 저장
        downloader.save_repo_list(repos, args.output)

        # 상위 5개 출력
        print(f"\n=== 상위 {min(5, len(repos))}개 레포 ===")
        for i, repo in enumerate(repos[:5], 1):
            print(f"{i}. {repo['name']}")
            print(f"   ⭐ {repo['stars']:,} | 🍴 {repo['forks']:,}")
            print(f"   {repo['description'][:80]}...")
            print()

        # Rate limit 확인
        downloader.check_rate_limit()

    except ValueError as e:
        print(f"❌ {e}")
    except KeyboardInterrupt:
        print("\n\n중단됨")
    except Exception as e:
        print(f"\n❌ 에러 발생: {e}")
        import traceback
        traceback.print_exc()


if __name__ == '__main__':
    main()