#!/usr/bin/python3

import os
import sys
import subprocess
import datetime
import time
import shlex
import logging
import re
import psutil
import configparser
from datetime import timedelta
from collections import OrderedDict
from pathlib import Path

logging.basicConfig(filename='{}/.sysangel.log'.format(str(Path.home())), filemode='a',
        format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)

backupPoints = []

class ConfReader:
    isEnabled = False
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
    def __init__(self):
        self.conf = ConfReader('angel.conf')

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

class Snapshoter:
    def __init__(self):
        self.supported = True
        logging.info("Starting snapshoting operations")
        self.conf = ConfReader('angel.conf')
        if not self.checkFilesystemType(self.conf.host_dest) == "btrfs":
            msg = "Snapshots are not supported, filesystem must be BTRFS"
            print(msg, file=sys.stderr)
            logging.error(msg)
            self.supported = False

    def isSupported(self):
        return self.supported

    def createSnapshotDir(self, dir):
        if not os.path.exists(dir):
            try:
                os.makedirs(dir)
            except PermissionError:
                os.system('sudo mkdir -p {}'.format(dir))

    def getSnapshotTimestamp(self, period):
        print("timestamp")
        if period == "hourly":
            format = '%d%m%y%H%M'
        elif period == "daily":
            format = '%d%m%y'
        elif period == "weekly":
            format = '%d%m%y'
        elif period == "monthly":
            format = '%d%m%y'
        else:
            msg = "Unknown period provided to snapshoter"
            print(msg, file=sys.stderr)
            logging.error(msg)
            return ''

        now = datetime.datetime.now()
        timestamp = now.strftime(format)
        return timestamp

    def createSnapshot(self, destdir, period):
        timestamp = self.getSnapshotTimestamp(period)
        dest = os.path.basename(destdir)
        snap_dir = "{}/snapshots".format(destdir)
        snapshot_path = "{}/{}/{}_{}".format(snap_dir, period, dest, timestamp)
        cmd = ["btrfs", "subvolume", "snapshot", "-r" , destdir, snapshot_path]
        subprocess.run(cmd)
    
    def createHourlySnapshot(self):
        snap_dir = "{}/snapshots/hourly".format(self.conf.host_dest)
        self.createSnapshotDir(snap_dir)
        self.createSnapshot(self.conf.host_dest, "hourly")

    def createDailySnapshot(self):
        snap_dir = "{}/snapshots/daily".format(self.conf.host_dest)
        self.createSnapshotDir(snap_dir)
        self.createSnapshot(self.conf.host_dest, "daily")
    
    def createWeeklySnapshot(self):
        snap_dir = "{}/snapshots/weekly".format(self.conf.host_dest)
        self.createSnapshotDir(snap_dir)
        self.createSnapshot(self.conf.host_dest, "weekly")

    def createMonthlySnapshot(self):
        snap_dir = "{}/snapshots/monthly".format(self.conf.host_dest)
        self.createSnapshotDir(snap_dir)
        self.createSnapshot(self.conf.host_dest, "monthly")

    def deleteSnapshot(self, destdir, period, snapshot):
        snap_dir = "{}/snapshots/{}".format(destdir, period)
        snapshot_path = "{}/{}".format(snap_dir, snapshot)
        cmd = ["sudo", "btrfs", "subvol", "delete", snapshot_path]
        subprocess.run(cmd)

    def snapshotExists(self, period ,snapshot):
        print("Exists")

    def getOldestSnapshot(self, period):
        print("oldenst")
    
    def getNewestSnapshot(self, period):
        print("Newest")

    def getExpiredSnapshots(self, period):
        print("Expired")

    def deleteExpiredSnapshots(self, period):    
        print("delete expired")

    def checkFilesystemType(self, base):
        root_type = ""
        for part in psutil.disk_partitions():
            if part.mountpoint == '/':
                root_type = part.fstype
                continue
            if base.startswith(part.mountpoint):
                return part.fstype
        return root_type

    def getFilesystemSize(self, base):
        statvfs = os.statvfs(base)
        return statvfs.f_frsize * statvfs.f_blocks/1024/1024/1024
        
    def getFilesystemAvailableSpace(self, base):
        statvfs = os.statvfs(base)
        return statvfs.f_frsize * statvfs.f_bavail/1024/1024/1024

    def spaceIsOk(self):
        minimum_allowed = 10
        total = self.getFilesystemSize()
        available = self.getFilesystemAvailableSpace()
        allowedPercent = (total * minimum_allowed) / 100 
        if (available >= allowedPercent):
            return True
        else:
            return False

def main():
    
    setup = Setup()
    snapshoter = Snapshoter()
    snapshoting = snapshoter.isSupported()

    setup.init()

    for bp in backupPoints:
        bp.doBackup()

    if snapshoting:
        snapshoter.createHourlySnapshot()


    setup.finalize()

if __name__ == "__main__":
    main()
