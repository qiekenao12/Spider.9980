import json
import os

class ConfigManager:
    def __init__(self, config_file='config.json'):
        self.config_file = config_file
        self.default_config = {
            "notification": {
                "sckey": "",
                "title": "BossComing",
                "content": "别摸鱼了！"
            },
            "app_switch": {
                "use_vscode": True,
                "custom_app_path": ""
            }
        }

    def load_config(self):
        """加载配置，如果文件不存在则返回默认配置"""
        print(f"ConfigManager: 尝试加载配置文件 {self.config_file}")
        
        if not os.path.exists(self.config_file):
            print("配置文件不存在，返回默认配置")
            return self.default_config
        
        try:
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config = json.load(f)
                print("配置文件读取成功")
                
                # 简单的合并逻辑，确保新字段存在
                for section, values in self.default_config.items():
                    if section not in config:
                        config[section] = values
                        print(f"添加缺失的section: {section}")
                    else:
                        for key, val in values.items():
                            if key not in config[section]:
                                config[section][key] = val
                                print(f"添加缺失的key: {section}.{key} = {val}")
                
                return config
        except Exception as e:
            print(f"配置文件读取失败: {e}，返回默认配置")
            return self.default_config

    def get_config(self):
        return self.load_config()

    def update_config(self, new_config):
        """更新并保存配置"""
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(new_config, f, indent=4, ensure_ascii=False)
        except Exception as e:
            print(f"保存配置失败: {e}")
