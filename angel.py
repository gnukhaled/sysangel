#!/usr/bin/python3

import os
import sys
import subprocess
import shlex
import logging
from pathlib import Path
import configparser

logging.basicConfig(filename='{}/.sysangel.log'.format(str(Path.home())), filemode='a',
        format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)

backupPoints = []

class ConfReader:
    user = ''
    group = ''
    host = ''
    uuid = ''
    dev = ''
    isEnabled = False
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
            
class Setup:
    def __init__(self, conffile):
        self.conffile = conffile
        self.conf = ConfReader(self.conffile)

    def createDirectory(self, dir):
        if not os.path.exists(dir):
            try:
                os.makedirs(dir)
            except PermissionError:
                os.system('sudo mkdir -p {}'.format(dir))

    def deleteDirectory(self, dir):
        if os.path.exists(dir):
            try:
                os.rmdir(dir)
            except PermissionError:
                os.system('sudo rmdir {}'.format(dir))

    def mountFilesystem(self, dev, dir):
        if not os.path.ismount(dir):
            os.system('sudo mount {} {}'.format(dev, dir))

    def unmountFilesystem(self, dev, dir):
        if os.path.ismount(dir):
            try:
                os.system('sudo umount {}'.format(dev))
            except:
                logging.warning("Failed to unmount device {}, probably someone else is using it.".format(dev))

    def lock(self):
        if os.path.isfile(self.conf.lock_file):
            sys.exit(0)
        else:
            f = open(self.conf.lock_file, "w")
            if f:
                f.write(str(os.getpid()))
            else:
                print("Error creating lock file {}".format(self.conf.lock_file), file=sys.stderr)

    def unlock(self):
         if os.path.isfile(self.conf.lock_file):
            try:
                os.remove(self.conf.lock_file)
            except:
                os.system("sudo rm -f {}".format(self.conf.lock_file))

    def init(self):
        self.lock()
        self.createDirectory(self.conf.base_dir)
        self.mountFilesystem(self.conf.dev, self.conf.base_dir)
        self.createDirectory(self.conf.host_dest)

    def finalize(self):
        #self.unmountFilesystem(self.conf.dev, self.conf.base_dir)
        #self.deleteDirectory(self.conf.base_dir)
        self.unlock()

class BackupPoint:
    excludes = ''
    list = ''
    enabled = ''

    def __init__(self, bpname):
        self.name = bpname

    def setStatus(self, enabled):
        self.enabled = enabled

    def isEnabled(self):
        if self.enabled == 'yes':
            return True
        else:
            return False
    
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
                self.list += '--exclude={} '.format(elem.strip())
        else:
            return ''
        return self.list

    def setDeletionStatus(self, delete):
        self.delete = delete
    
    def getDeletionStatus(self):
        if self.delete == 'yes':
            return True
        else:
            return False

    def prepBackupCommand(self):
        deloption = ''
        if self.getDeletionStatus():
            deloption = '--delete' 
        bkpcmd = shlex.split("/usr/bin/rsync -av --perms --times {} {} {} {}".format(
                        deloption, self.getExcludes(), self.getSource(), self.getDest()))
        return bkpcmd

    def log(self,ret):
        if ret == 0:
            msg = 'Successful backup of {}'.format(self.name)
            logging.info(msg)
            print(msg)
        else:
            msg = 'Error backing up {}'.format(self.name)
            logging.error(msg)
            print(msg)

    def doBackup(self):
        if (self.isEnabled()):
            process = subprocess.Popen(self.prepBackupCommand(), 
                                        stdout=subprocess.PIPE,
                                        stderr=subprocess.STDOUT)
            output = process.communicate()
            returncode = process.returncode
            self.log(returncode)
        return True

def main():
    
    setup = Setup('angel.conf')

    setup.init()
    for bp in backupPoints:
        bp.doBackup()
    setup.finalize()

if __name__ == "__main__":
    main()
