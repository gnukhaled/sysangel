import configparser

config = configparser.ConfigParser()

config.read('backup.ini')

for section in config.sections():
    if section == 'BP_VMS':
        print(config[section]['enabled'])