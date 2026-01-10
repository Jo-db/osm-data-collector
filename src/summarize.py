import os
import json
import pandas as pd

# [전체 구조 설명]
# 1. 경로 탐색: 'dataset/json' 폴더가 있는지 확인하고, 없으면 기본 'dataset' 폴더를 봅니다.
# 2. 데이터 추출: 각 JSON 파일에서 ID, 유저, 이상 사유, 수정 통계를 뽑아냅니다.
# 3. 엑셀 저장: Pandas를 이용해 표 형태로 정리하여 엑셀 파일로 내보냅니다.

def summarize_dataset(base_path='dataset'):
    # [경로 수정] 분리된 구조에 맞춰 json 폴더를 우선적으로 탐색합니다.
    json_folder = os.path.join(base_path, 'json')
    
    if not os.path.exists(json_folder):
        # 만약 분리 전이라면 기존처럼 base_path를 직접 탐색합니다.
        json_folder = base_path 
        if not os.path.exists(json_folder):
            print(f">>> [오류] '{json_folder}' 폴더를 찾을 수 없습니다.")
            return

    summary_list = []
    print(f">>> '{json_folder}' 폴더에서 데이터를 분석 중입니다...")
    
    for filename in os.listdir(json_folder):
        # summary_ 또는 outlier_ 로 시작하는 파일만 처리
        if filename.endswith('.json') and ('summary_' in filename or 'outlier_' in filename):
            
            # 파일명에서 ID 추출 (백업용)
            try:
                file_id = filename.split('_')[1].split('.')[0]
            except:
                file_id = "Unknown"

            file_path = os.path.join(json_folder, filename)
            with open(file_path, 'r', encoding='utf-8') as f:
                try:
                    data = json.load(f)
                    
                    # JSON 내부의 id 필드가 있으면 쓰고, 없으면 파일명의 ID 사용
                    final_id = data.get("id") if data.get("id") else file_id
                    
                    # 리스트 형태인 reasons에서 첫 번째 이름만 가져오기
                    reason_list = data.get("reasons", [])
                    main_reason = reason_list[0].get("name") if reason_list else "N/A"
                    
                    row = {
                        "ID": final_id,
                        "User": data.get("user", "N/A"),
                        "Anomaly_Reason": main_reason,
                        "Create": data.get("create", 0),
                        "Modify": data.get("modify", 0),
                        "Delete": data.get("delete", 0),
                        "Comment": data.get("comment", ""),
                        "Date": data.get("date", "N/A")
                    }
                    summary_list.append(row)
                except Exception as e:
                    print(f"!!! {filename} 처리 실패: {e}")

    if not summary_list:
        print(">>> 분석할 데이터가 없습니다. 수집기(collector.py)를 먼저 실행해 주세요.")
        return

    # 엑셀 파일로 저장
    df = pd.DataFrame(summary_list)
    output_file = 'final_report.xlsx'
    
    try:
        df.to_excel(output_file, index=False)
        print(f"\n>>> 분석 완료: {len(df)}개의 항목이 '{output_file}'에 저장되었습니다.")
        
        # 간단한 통계 보여주기
        print("\n[이상 사유별 분포 요약]")
        print(df['Anomaly_Reason'].value_counts())
        
    except Exception as e:
        print(f">>> 엑셀 저장 중 오류 발생: {e}")
        print("힌트: 엑셀 파일이 이미 열려 있다면 닫고 다시 실행해 보세요.")

if __name__ == "__main__":
    summarize_dataset()
