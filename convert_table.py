"""
从 DevTools Cookies 表格格式转换为 Netscape cookie.txt
"""
import sys
from datetime import datetime

def parse_expiry(expiry_str):
    """解析过期时间"""
    if expiry_str.strip().casefold() in ("工作階段", "session", ""):
        return ""  # Netscape uses an empty expiry field for session cookies.
    
    try:
        # 解析 ISO 格式：2026-02-07T07:57:22.939Z
        dt = datetime.fromisoformat(expiry_str.replace('Z', '+00:00'))
        return int(dt.timestamp())
    except:
        # 如果解析失败，返回1年后
        return int(datetime.now().timestamp()) + 31536000

def convert_table_to_netscape(input_file, output_file='cookie.txt'):
    """转换表格格式到 Netscape 格式"""
    
    with open(input_file, 'r', encoding='utf-8') as f:
        lines = f.readlines()
    
    cookies = []
    for line in lines:
        parts = line.strip().split('\t')
        if len(parts) < 4:
            continue
        
        name = parts[0]
        value = parts[1]
        domain = parts[2].lower()
        hostname = domain.lstrip('.')
        if hostname != 'books.com.tw' and not hostname.endswith('.books.com.tw'):
            continue
        path = parts[3]
        expires_str = parts[4] if len(parts) > 4 else "工作階段"
        
        # 转换过期时间
        expiration = parse_expiry(expires_str)
        
        # 判断是否是主域
        flag = 'TRUE' if domain.startswith('.') else 'FALSE'
        
        # 安全标志（简化处理，都设为FALSE）
        secure = 'FALSE'
        
        cookies.append({
            'domain': domain,
            'flag': flag,
            'path': path,
            'secure': secure,
            'expiration': expiration,
            'name': name,
            'value': value
        })
    
    # 写入 Netscape 格式
    with open(output_file, 'w', encoding='utf-8') as f:
        f.write("# Netscape HTTP Cookie File\n")
        f.write("# This file was generated from DevTools table\n")
        f.write("# Edit at your own risk.\n\n")
        
        for cookie in cookies:
            line = f"{cookie['domain']}\t{cookie['flag']}\t{cookie['path']}\t{cookie['secure']}\t{cookie['expiration']}\t{cookie['name']}\t{cookie['value']}\n"
            f.write(line)
    
    print(f"✅ 成功转换 {len(cookies)} 个 cookies 到 {output_file}")

if __name__ == '__main__':
    if len(sys.argv) < 2:
        print("使用方法: python convert_table.py cookies_table.txt")
    else:
        convert_table_to_netscape(sys.argv[1])
