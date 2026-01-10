import os
import time
import requests
import json

# [환경 설정]
os.environ["PYTHONUTF8"] = "1"
API_TOKEN = "09518ae8433ce0015b1303e3390913165c72066a"
USER_EMAIL = "db0105000@gmail.com"

# 1. 저장 경로를 각각 분리하여 설정합니다.
BASE_DIR = 'dataset'
JSON_DIR = os.path.join(BASE_DIR, 'json')
OSM_DIR = os.path.join(BASE_DIR, 'osm')

def organized_collector(total_pages=1, per_page=15):
    # 2. 각 폴더가 없으면 생성합니다.
    for directory in [JSON_DIR, OSM_DIR]:
        if not os.path.exists(directory):
            os.makedirs(directory)
            print(f">>> 폴더 생성 완료: {directory}")

    url = "https://osmcha.org/api/v1/changesets/"
    headers = {
        "Authorization": f"Token {API_TOKEN}",
        "User-Agent": f"Research-Bot/1.5 (Contact: {USER_EMAIL})"
    }

    for page in range(1, total_pages + 1):
        print(f"\n--- {page}페이지 수집 시작 ---")
        params = {
            "in_bbox": "126.0,33.0,130.0,39.0", # 한국 영역
            "is_suspect": "True",
            "page": page,
            "page_size": per_page
        }

        try:
            response = requests.get(url, headers=headers, params=params, timeout=40)
            if response.status_code != 200: break

            features = response.json().get('features', [])
            for feature in features:
                cs_id = feature['id']
                
                # 파일 경로 정의
                json_path = os.path.join(JSON_DIR, f"summary_{cs_id}.json")
                osm_path = os.path.join(OSM_DIR, f"raw_{cs_id}.osm")

                # 3. 중복 수집 방지: 두 파일이 모두 있을 때만 건너뜁니다.
                if os.path.exists(json_path) and os.path.exists(osm_path):
                    continue

                # JSON 요약본 저장 (json 폴더로)
                props = feature['properties']
                props['id'] = cs_id # 나중에 분석을 위해 ID를 내부에 포함
                with open(json_path, 'w', encoding='utf-8') as f:
                    json.dump(props, f, indent=4, ensure_ascii=False)

                # OSM 지도 데이터 저장 (osm 폴더로)
                osm_url = f"https://www.openstreetmap.org/api/0.6/changeset/{cs_id}/download"
                osm_res = requests.get(osm_url, timeout=20)
                if osm_res.status_code == 200:
                    with open(osm_path, 'wb') as f:
                        f.write(osm_res.content)
                
                print(f"ID {cs_id} 수집 완료 (JSON/OSM 분리 저장)")
                time.sleep(1.5)

        except Exception as e:
            print(f"에러 발생: {e}")
            break

if __name__ == "__main__":
    organized_collector(total_pages=1, per_page=5)
