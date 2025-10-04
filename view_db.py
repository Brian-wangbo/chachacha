import sqlite3
import sys

def view_tables():
    """显示数据库中的所有表"""
    conn = sqlite3.connect('risk_query.db')
    cursor = conn.cursor()
    cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
    tables = cursor.fetchall()
    
    print("=== 数据库中的表 ===")
    for i, table in enumerate(tables, 1):
        print(f"{i}. {table[0]}")
    
    conn.close()
    return [table[0] for table in tables]

def view_table_data(table_name):
    """显示指定表中的数据"""
    conn = sqlite3.connect('risk_query.db')
    cursor = conn.cursor()
    
    # 获取表结构
    cursor.execute(f"PRAGMA table_info({table_name});")
    columns = cursor.fetchall()
    column_names = [col[1] for col in columns]
    
    # 获取表数据
    cursor.execute(f"SELECT * FROM {table_name} LIMIT 10;")
    rows = cursor.fetchall()
    
    # 输出表头
    print(f"\n=== {table_name} 表数据 (前10条) ===")
    header = " | ".join(column_names)
    print(header)
    print("-" * len(header))
    
    # 输出数据行
    for row in rows:
        print(" | ".join([str(cell) for cell in row]))
    
    # 显示总记录数
    cursor.execute(f"SELECT COUNT(*) FROM {table_name};")
    count = cursor.fetchone()[0]
    print(f"\n总记录数: {count}")
    
    conn.close()

def main():
    """主函数"""
    tables = view_tables()
    
    if not tables:
        print("数据库中没有表")
        return
    
    while True:
        try:
            choice = input("\n请选择要查看的表 (输入表编号, 或输入'q'退出): ")
            
            if choice.lower() == 'q':
                break
            
            table_index = int(choice) - 1
            if 0 <= table_index < len(tables):
                view_table_data(tables[table_index])
            else:
                print("无效的表编号，请重新输入")
        
        except ValueError:
            print("请输入有效的数字")
        except Exception as e:
            print(f"发生错误: {e}")

if __name__ == "__main__":
    main() 