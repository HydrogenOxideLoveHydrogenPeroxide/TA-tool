import re
from datetime import datetime

def parse_homework_list(homework_list):
    """解析作业列表"""
    if not homework_list:
        return []
    
    parsed_list = []
    
    for row in homework_list:
        # 跳过无关行
        if not row or '作业' not in row or '\t' not in row:
            continue
        
        parts = row.split('\t')
        if len(parts) < 5:
            continue
        
        try:
            # 提取学生姓名
            user_attempt = parts[2].strip()
            student_name = re.sub(r'\u200b+', '', user_attempt)
            student_name = re.sub(r'\s*\(尝试\s*\d+.*?\)', '', student_name).strip()
            
            # 提取尝试次数
            attempt_match = re.search(r'尝试\s*(\d+)', user_attempt)
            attempt_number = int(attempt_match.group(1)) if attempt_match else 1
            
            # 解析提交日期
            submit_date_str = parts[3].strip()
            submit_date = None
            try:
                date_match = re.match(r'(\d{4})年(\d{1,2})月(\d{1,2})日\s*(\d{1,2}):(\d{1,2}):(\d{1,2})', submit_date_str)
                if date_match:
                    year, month, day, hour, minute, second = map(int, date_match.groups())
                    submit_date = datetime(year, month, day, hour, minute, second)
            except:
                pass
            
            # 解析截止日期
            deadline_str = parts[4].strip()
            deadline = None
            try:
                deadline_match = re.match(r'(\d{4})年(\d{1,2})月(\d{1,2})日', deadline_str)
                if deadline_match:
                    year, month, day = map(int, deadline_match.groups())
                    deadline = datetime(year, month, day)
            except:
                pass
            
            parsed_list.append({
                'student_name': student_name,
                'project_name': parts[1].strip(),
                'attempt_number': attempt_number,
                'submit_date': submit_date,
                'submit_date_str': submit_date_str,
                'deadline': deadline,
                'deadline_str': deadline_str
            })
            
        except Exception as e:
            continue
    
    return parsed_list
