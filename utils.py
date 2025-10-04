import requests
import json
import logging
from datetime import datetime
import csv
import io

def call_risk_api(name, id_card, mobile, appcode):
    """
    调用阿里云风险客户查询API
    
    参数:
        name: 客户姓名
        id_card: 身份证号
        mobile: 手机号
        appcode: 阿里云AppCode
        
    返回:
        (success, data, error_msg)
    """
    host = "https://jumjokk.market.alicloudapi.com"
    path = "/personal/disenforcement"
    
    headers = {
        'Authorization': f'APPCODE {appcode}',
        'Content-Type': 'application/x-www-form-urlencoded; charset=UTF-8'
    }
    
    payload = {
        'name': name,
        'idcard_number': id_card,
        'mobile_number': mobile
    }
    
    try:
        # 记录API请求日志
        logging.info(f"API Request - URL: {host+path}")
        logging.info(f"API Request - Payload: name={name}, id_card={id_card}, mobile={mobile}")
        
        # 发送请求
        response = requests.post(host + path, data=payload, headers=headers)
        
        # 记录返回状态
        logging.info(f"API Response - Status Code: {response.status_code}")
        
        # 检查HTTP状态码
        if response.status_code != 200:
            return False, None, f"API请求失败，状态码: {response.status_code}"
        
        # 解析JSON响应
        data = response.json()
        logging.info(f"API Response - Content: {data}")
        
        # 判断API响应是否成功
        if data.get('code') == 200 or data.get('success') == True:
            return True, data, None
        else:
            error_msg = data.get('msg', '未知错误')
            return False, data, error_msg
            
    except requests.RequestException as e:
        logging.error(f"API Request Exception: {str(e)}")
        return False, None, f"网络请求错误: {str(e)}"
    
    except json.JSONDecodeError as e:
        logging.error(f"JSON解析错误: {str(e)}, 原始内容: {response.text}")
        return False, None, "响应格式错误，无法解析JSON"
    
    except Exception as e:
        logging.error(f"未知错误: {str(e)}")
        return False, None, f"查询过程发生错误: {str(e)}"


def has_reached_query_limit(ip, default_limit, ip_query_model):
    """
    检查IP是否已达到查询限制
    
    参数:
        ip: 用户IP地址
        default_limit: 默认每日查询限制次数(对于新IP)
        ip_query_model: IP查询计数模型
        
    返回:
        (has_reached_limit, remaining_count)
    """
    today = datetime.utcnow().date()
    ip_record = ip_query_model.query.filter_by(ip_address=ip).first()
    
    if not ip_record:
        # 新IP，创建记录
        return False, default_limit
    
    # 检查是否是新的一天，如果是则重置计数
    if ip_record.last_reset < today:
        ip_record.query_count = 0
        ip_record.last_reset = today
    
    # 使用IP自定义的查询限制(如果设置了)或使用默认限制
    actual_limit = ip_record.query_limit if hasattr(ip_record, 'query_limit') else default_limit
    
    # 检查是否达到限制
    if ip_record.query_count >= actual_limit:
        return True, 0
    
    return False, actual_limit - ip_record.query_count


def generate_csv(query_records):
    """
    生成查询记录的CSV文件
    
    参数:
        query_records: 查询记录列表
        
    返回:
        CSV文件内容
    """
    output = io.StringIO()
    writer = csv.writer(output)
    
    # 写入表头
    writer.writerow([
        '查询ID', '姓名', '身份证号', '手机号', '查询时间', 
        'IP地址', '风险命中', '风险记录数', '查询结果'
    ])
    
    # 写入数据
    for record in query_records:
        writer.writerow([
            record.query_id,
            record.name,
            record.id_card,
            record.mobile,
            record.formatted_query_time,
            record.ip_address,
            '是' if record.risk_hit else '否',
            record.risk_count,
            record.result_json
        ])
    
    return output.getvalue()


def parse_risk_result(data):
    """
    解析风险查询结果
    
    参数:
        data: API返回的JSON数据
        
    返回:
        (risk_hit, risk_count, formatted_data)
    """
    if not data:
        return False, 0, {}
    
    risk_hit = False
    risk_count = 0
    
    # 检查新版API返回格式
    if 'data' in data and isinstance(data['data'], dict):
        if 'caseCount' in data['data']:
            risk_count = data['data'].get('caseCount', 0)
            risk_hit = risk_count > 0
    # 兼容旧版API格式
    elif 'Data' in data and data.get('Code') == '0':
        risk_hit = data['Data'].get('hit', False)
        risk_count = 1 if risk_hit else 0
    
    return risk_hit, risk_count, data 