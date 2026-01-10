import os
import pandas as pd
import xml.etree.ElementTree as ET
from tqdm import tqdm

class OSMDatasetBuilder:
    def __init__(self, root_dir, label_file, output_file):
        self.root_dir = root_dir
        self.label_file = label_file
        self.output_file = output_file

    def load_labels(self):
        """
        [수정됨] 실제 파일에 있는 이름(SPAM, Import, Tagging Error)을 그대로 사용합니다.
        """
        print(f"Loading labels from {self.label_file}...")
        try:
            df_labels = pd.read_csv(self.label_file)
        except Exception as e:
            print(f"Error reading CSV: {e}")
            return pd.DataFrame()

        # 1. 공백 제거 (컬럼명 앞뒤에 실수로 들어간 공백만 제거)
        df_labels.columns = df_labels.columns.str.strip()
        
        # 2. Y/N -> 1/0 변환 함수
        def map_binary(val):
            # 값이 문자열이면 대문자로 바꿔서 비교, 아니면 0 처리
            if isinstance(val, str):
                if val.strip().upper() == 'Y': return 1
            return 0 

        # 3. 실제 컬럼명을 그대로 리스트로 지정 (대소문자, 띄어쓰기 정확해야 함)
        # 확인해주신 이름: SPAM, Import, Tagging Error
        target_cols = ['SPAM', 'Import', 'Tagging Error']
        
        for col in target_cols:
            if col in df_labels.columns:
                df_labels[col] = df_labels[col].apply(map_binary)
            else:
                print(f"Warning: Column '{col}' not found in CSV. Filled with 0.")
                df_labels[col] = 0

        # 결과에 필요한 컬럼만 선택
        # 'changeset' 컬럼 확인
        id_col = 'changeset'
        if id_col not in df_labels.columns:
            # 혹시 id값이 첫번째 컬럼에 있다면 이름 변경 없이 그대로 사용
            id_col = df_labels.columns[0]
            
        return df_labels[[id_col] + target_cols]

    def parse_single_xml(self, file_path, changeset_id):
        try:
            tree = ET.parse(file_path)
            root = tree.getroot()
            
            comment_text = ""
            tag_tokens = []

            for element in root.iter():
                if element.tag == 'tag':
                    k = element.get('k', '')
                    v = element.get('v', '')
                    if not k: continue 

                    if k == 'comment':
                        comment_text = v
                    else:
                        token = f"{k.lower()}={v.lower()}"
                        tag_tokens.append(token)

            clean_comment = comment_text.lower() if comment_text else ""
            final_text = f"{clean_comment} {' '.join(tag_tokens)}".strip()
            
            # 여기서 changeset ID는 정수로 변환하여 라벨 데이터와 타입 일치시킴
            return {
                'changeset': int(changeset_id), 
                'text': final_text
            }

        except Exception:
            return None

    def process_xml_files(self):
        print(f"Scanning XML files in {self.root_dir}...")
        extracted_data = []
        
        for subdir, dirs, files in os.walk(self.root_dir):
            for file in tqdm(files, desc=f"Processing {os.path.basename(subdir)}", leave=False):
                if file.endswith('.xml'):
                    file_path = os.path.join(subdir, file)
                    changeset_id = os.path.splitext(file)[0]
                    
                    if changeset_id.isdigit():
                        result = self.parse_single_xml(file_path, changeset_id)
                        if result:
                            extracted_data.append(result)
        
        return pd.DataFrame(extracted_data)

    def run(self):
        # 1. 라벨 로드
        df_labels = self.load_labels()
        
        # 2. 피처 추출
        df_features = self.process_xml_files()
        
        if df_features.empty:
            print("Error: No features extracted.")
            return

        print("Merging features and labels...")
        
        # 병합 기준 컬럼 이름 맞추기 (라벨 쪽 ID 컬럼명이 'changeset'이 아닐 경우 대비)
        label_id_col = df_labels.columns[0] # 라벨 파일의 첫번째 컬럼(ID)
        
        # merge: features의 'changeset' 컬럼과 labels의 첫번째 컬럼을 기준으로 병합
        df_final = pd.merge(df_features, df_labels, left_on='changeset', right_on=label_id_col, how='inner')
        
        # 만약 ID 컬럼 이름이 달라서 두 개가 생겼다면 중복 제거 (깔끔하게 정리)
        if 'changeset' != label_id_col:
            df_final = df_final.drop(columns=[label_id_col])

        # 4. 저장
        print(f"Saving dataset to {self.output_file}...")
        df_final.to_csv(self.output_file, index=False)
        
        print("-" * 30)
        print(f"Success! Dataset Shape: {df_final.shape}")
        print(f"Columns: {list(df_final.columns)}")
        print(df_final.head())

# --- 실행부 ---
if __name__ == "__main__":
    # 코랩 경로
    base_path = "/content/trainingdata" 
    
    processor = OSMDatasetBuilder(
        root_dir=os.path.join(base_path, "cache"),        
        label_file=os.path.join(base_path, "changesets.csv"), 
        output_file="dataset.csv" 
    )
    
    processor.run()
