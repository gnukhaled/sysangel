#!/usr/bin/python3

import configparser

backupPoints = []

class BackupPoint:
    excludes = ''
    list = ''
    def __init__(self, bpname):
        self.name = bpname
    def setStatus(self, enabled):
        if enabled == 'yes':
            return True
        else:
            return False
    def isEnabled(self):
        return self.enabled
    
    def setSource(self,source):
        self.source = source
    
    def getSource(self):
        return self.source
    
    def setDest(self, destination):
        self.destination = destination
    
    def getDest(self):
        return self.destination
    
    def setExclude(self, excludes):
        self.excludes = excludes
    
    def getExcludes(self):
        if (len(self.excludes)):
            excList = self.excludes.split(',')
            for elem in excList:
                self.list += '--exclude={} '.format(elem)
        else:
            return None
        return self.list

    def setDeletionStatus(self, delete):
        self.delete = delete
    
    def getDeletionStatus(self):
        if self.delete == 'yes':
            return True
        else:
            return False
                

class ConfReader:
    user = ''
    group = ''
    host = ''
    uuid = ''
    dev = ''
    isEnabled = True
    base_dir = ''
    user_dir = ''
    data_dir = ''
    host_dest = ''
    lock_file = ''

    def __init__(self, conffile):
        config = configparser.ConfigParser(interpolation=configparser.ExtendedInterpolation())
        config.read(conffile)
        for section in config.sections():
            if 'BP_' in section:
                bp = BackupPoint(section)
                if config[section]['enabled']:
                    bp.setStatus(config[section]['enabled'])
                
                if config[section]['source']:
                    bp.setSource(config[section]['source'])
                
                if config[section]['destination']:
                    bp.setDest(config[section]['destination'])
                
                if config[section]['delete']:
                    bp.setDeletionStatus(config[section]['delete'])
               
                if config[section]['exclude']:
                    bp.setExclude(config[section]['exclude'])

                backupPoints.append(bp)
            
            if section == 'COMMON':
                if config[section]['user']:
                    self.user = config['COMMON']['user']
                
                if config[section]['group']:
                    self.group = config['COMMON']['group']
                
                if config[section]['backup_enabled']:
                    if config[section]['backup_enabled'] == "yes":
                        self.isEnabled = True
                    else:
                        self.isEnabled = False

            if section == 'DISK':
                if config[section]['UUID']:
                    self.uuid = config['DISK']['UUID']
                
                if config[section]['BASE_DIR']:
                    self.base_dir = config[section]['BASE_DIR']

            if section == 'PATHS':
                if config[section]['DISK_DEV']:
                    self.dev = config[section]['DISK_DEV']
               
                if config[section]['HOME_DIR']:
                    self.user_dir = config[section]['HOME_DIR']
                
                if config[section]['DATA_DIR']:
                    self.data_dir = config[section]['DATA_DIR']
                
                if config[section]['HOST_DEST']:
                    self.host_dest = config[section]['HOST_DEST']
                
                if config[section]['LOCK_FILE']:
                    self.lock_file = config[section]['LOCK_FILE']
            

def main():
    cr = ConfReader('angel.conf')
    print(cr.lock_file)
    for x in backupPoints:
        print(x.getExcludes())
if __name__ == "__main__":
    main()
