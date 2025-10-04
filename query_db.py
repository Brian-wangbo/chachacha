import sqlite3
import json

def execute_query():
    """执行自定义SQL查询"""
    conn = sqlite3.connect('risk_query.db')
    conn.row_factory = sqlite3.Row
    cursor = conn.cursor()
    
    while True:
        print("\n===== SQLite查询工具 =====")
        print("输入SQL查询语句，输入'exit'退出")
        print("示例: SELECT * FROM users")
        
        sql = input("\n> ")
        if sql.lower() == 'exit':
            break
        
        try:
            cursor.execute(sql)
            rows = cursor.fetchall()
            
            if sql.strip().lower().startswith(('insert', 'update', 'delete')):
                print(f"执行成功，影响了 {cursor.rowcount} 行")
                conn.commit()
                continue
                
            if not rows:
                print("查询没有返回任何结果")
                continue
                
            # 获取列名
            columns = [desc[0] for desc in cursor.description]
            
            # 打印列名
            header = " | ".join(columns)
            print("\n" + header)
            print("-" * len(header))
            
            # 打印行数据
            for row in rows:
                row_data = []
                for column in columns:
                    if column == 'result_json' and row[column]:
                        try:
                            # 预览JSON数据
                            json_data = json.loads(row[column])
                            row_data.append("<JSON数据>")
                        except:
                            row_data.append(row[column][:30] + "..." if len(row[column]) > 30 else row[column])
                    else:
                        row_data.append(str(row[column]))
                print(" | ".join(row_data))
            
            print(f"\n总计返回 {len(rows)} 条记录")
            
        except sqlite3.Error as e:
            print(f"SQL错误: {e}")
    
    conn.close()

if __name__ == "__main__":
    execute_query() 