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

if os.path.exists('/etc/angel.conf'):
    conf_file = '/etc/angel.conf'
else:
    conf_file = 'angel.conf'

logging.basicConfig(filename='{}/.sysangel.log'.format(str(Path.home())), filemode='a',
        format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)

#logging.basicConfig(filename='/var/log/sysangel.log', filemode='a',
#        format='%(asctime)s - %(levelname)s - %(message)s', level=logging.INFO)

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
    alreadyMounted = False
    def __init__(self):
        self.conf = ConfReader(conf_file)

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
        else:
            self.alreadyMounted = True

    def unmountFilesystem(self, dev, dir):
        if os.path.ismount(dir) and not self.alreadyMounted:
            try:
                os.system('sudo umount {}'.format(dev))
            except:
                logging.warning("Failed to unmount device {}, probably someone else is using it.".format(dev))

    def lock(self):
        if os.path.isfile(self.conf.lock_file):
            f = open(self.conf.lock_file,"r")
            pid = f.read()
            f.close()
            if psutil.pid_exists(int(pid)):
                sys.exit(0)
            else:
                f = open(self.conf.lock_file, "w")
                if f:
                    f.write(str(os.getpid()))
                else:
                    print("Error creating lock file {}".format(self.conf.lock_file), file=sys.stderr)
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
        self.createDirectory(self.conf.base_dir+"/snapshots")
        self.mountFilesystem(self.conf.dev, self.conf.base_dir)
        self.createDirectory(self.conf.host_dest)

    def finalize(self):
        self.unmountFilesystem(self.conf.dev, self.conf.base_dir)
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
    resume = True
    resume_percentage = 10

    policy = {'hourly':1, 
              'daily':7, 
              'weekly':30, 
              'monthly':365
    }
    
    dateFormats = { 'hourly':'%d%m%y%H%M',
                    'daily': '%d%m%y',
                    'weekly': '%d%m%y',
                    'monthly': '%d%m%y'
    }

    def __init__(self):
        self.supported = True
        logging.info("Starting snapshoting operations")
        self.conf = ConfReader(conf_file)
        self.destdir = self.conf.host_dest
        self.snapshot_base = self.conf.base_dir+"/snapshots"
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
        if period == "hourly":
            format = self.dateFormats.get('hourly')
        elif period == "daily":
            format = self.dateFormats.get('daily')
        elif period == "weekly":
            format = self.dateFormats.get('weekly')
        elif period == "monthly":
            format = self.dateFormats.get('monthly')
        else:
            msg = "Unknown period provided to snapshoter"
            print(msg, file=sys.stderr)
            logging.error(msg)
            return ''

        now = datetime.datetime.now()
        timestamp = now.strftime(format)
        return timestamp

    def createSnapshot(self, period):
        timestamp = self.getSnapshotTimestamp(period)
        dest = os.path.basename(self.destdir)
        snap_dir = self.snapshot_base
        snapshot_name = "{}_{}".format(dest, timestamp)
        snapshot_path = "{}/{}/{}".format(snap_dir, period, snapshot_name)
        if not self.snapshotExists(period, snapshot_name):
            cmd = ["sudo", "btrfs", "subvolume", "snapshot", "-r" , self.destdir, snapshot_path]
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            output = process.communicate()
            returncode = process.returncode
        else:
            self.deleteSnapshot(period, snapshot_name)
            cmd = ["sudo","btrfs", "subvolume", "snapshot", "-r" , self.destdir, snapshot_path]
            process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
            output = process.communicate()
            returncode = process.returncode

    def createHourlySnapshot(self):
        snap_dir = "{}/hourly".format(self.snapshot_base)
        self.createSnapshotDir(snap_dir)
        self.createSnapshot("hourly")

    def createDailySnapshot(self):
        snap_dir = "{}/daily".format(self.snapshot_base)
        self.createSnapshotDir(snap_dir)
        self.createSnapshot("daily")
    
    def createWeeklySnapshot(self):
        snap_dir = "{}/weekly".format(self.snapshot_base)
        self.createSnapshotDir(snap_dir)
        self.createSnapshot("weekly")

    def createMonthlySnapshot(self):
        snap_dir = "{}/monthly".format(self.snapshot_base)
        self.createSnapshotDir(snap_dir)
        self.createSnapshot("monthly")

    def deleteSnapshot(self, period, snapshot):
        snap_dir = "{}/{}".format(self.snapshot_base, period)
        snapshot_path = "{}/{}".format(snap_dir, snapshot)
        cmd = ["sudo", "btrfs", "subvol", "delete", snapshot_path]
        process = subprocess.Popen(cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        output = process.communicate()
        returncode = process.returncode

    def snapshotExists(self, period ,snapshot):
        snap_dir = "{}/{}".format(self.snapshot_base, period)
        snapshot_path = "{}/{}".format(snap_dir, snapshot)
        if os.path.exists(snapshot_path):
           return True
        else:
           return False

    def getOldestSnapshot(self, period):
        snapshotdate_map = {}
        snap_dir = "{}/{}".format(self.snapshot_base, period)
        dest = os.path.basename(self.destdir)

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
        subfolders = [f.name for f in os.scandir(snap_dir) if f.is_dir()]
        for snapshot in subfolders:
            exp = re.compile("{}_(.*)".format(dest))
            try:
                date = exp.search(snapshot).group(1)
            except Exception:
                print("Error extracting snapshot time for {}".format(snapshot), file=sys.stderr)
                sys.exit(-1) # Don't exit
            if date:
               snapshotdate_map[snapshot] = datetime.datetime.strptime(date, format)

        sorted_snapshotdate_map = OrderedDict(sorted(snapshotdate_map.items(), key=lambda x: x[1]))
        if len(list(sorted_snapshotdate_map.keys())) > 0:
            oldest = list(sorted_snapshotdate_map.keys())[0]
        else: 
            return 

        return oldest
    
    def getNewestSnapshot(self, period):
        snapshotdate_map = {}
        snap_dir = "{}/{}".format(self.snapshot_base, period)
        dest = os.path.basename(self.destdir)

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
        subfolders = [f.name for f in os.scandir(snap_dir) if f.is_dir()]
        for snapshot in subfolders:
            exp = re.compile("{}_(.*)".format(dest))
            try:
                date = exp.search(snapshot).group(1)
            except Exception:
                print("Error extracting snapshot time for {}".format(snapshot), file=sys.stderr)
                sys.exit(-1) # Don't exit
            if date:
               snapshotdate_map[snapshot] = datetime.datetime.strptime(date, format)

        sorted_snapshotdate_map = OrderedDict(sorted(snapshotdate_map.items(), key=lambda x: x[1]))
        if len(list(sorted_snapshotdate_map.keys())) > 0:
            newest = list(sorted_snapshotdate_map.keys())[-1]
        else:
            return

        return newest

    def deletePeriodExpiredSnapshots(self, period):    
        snapshotdate_map = {}
        snap_dir = "{}/{}".format(self.snapshot_base, period)
        dest = os.path.basename(self.destdir)

        if period == "hourly":
            format = self.dateFormats.get('hourly')
        elif period == "daily":
            format = self.dateFormats.get('daily')
        elif period == "weekly":
            format = self.dateFormats.get('weekly')
        elif period == "monthly":
            format = self.dateFormats.get('monthly')
        else:
            msg = "Unknown period provided to snapshoter"
            print(msg, file=sys.stderr)
            logging.error(msg)
            return '' 
        if os.path.exists(snap_dir):
            subfolders = [f.name for f in os.scandir(snap_dir) if f.is_dir()]
        else:
            return 

        for snapshot in subfolders:
            exp = re.compile("{}_(.*)".format(dest))
            try:
                date = exp.search(snapshot).group(1)
            except Exception:
                print("Error extracting snapshot time for {}".format(snapshot), file=sys.stderr)
                sys.exit(-1) # Don't exit
            if date:
                snapshotdate_map[snapshot] = datetime.datetime.strptime(date, format)

        sorted_snapshotdate_map = OrderedDict(sorted(snapshotdate_map.items(), key=lambda x: x[1]))
        if len(list(sorted_snapshotdate_map.keys())) > 0:
            newest = list(sorted_snapshotdate_map.keys())[-1]
        else:
            return

        for snapshot, date in sorted_snapshotdate_map.items():
            diff = sorted_snapshotdate_map[newest] - date
            if diff.days >= self.policy.get(period):
                snapshot_path = "{}/{}".format(snap_dir, snapshot)
                cmd = ["sudo", "btrfs", "subvol", "delete", snapshot_path]
                subprocess.run(cmd)

    def deleteExpiredSnapshots(self):
        for period in self.policy.keys():
            self.deletePeriodExpiredSnapshots(period)

    def snapshotCountByPeriod(self, period):
        count = 0
        snap_dir = "{}/{}".format(self.snapshot_base, period)
        subfolders = [f.name for f in os.scandir(snap_dir) if f.is_dir()]
        if len(subfolders) > 0:
            return len(subfolders)
        else:
            return 0

    def snapshotCount(self):
        count = 0
        for period in self.policy.keys():
            count += self.snapshotCountByPeriod(period)
        return count

    def checkFilesystemType(self, base):
        root_type = ""
        for part in psutil.disk_partitions():
            if part.mountpoint == base:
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

    def capacityOk(self):
        total = self.getFilesystemSize(self.destdir)
        available = self.getFilesystemAvailableSpace(self.destdir)
        allowedPercent = (total * self.resume_percentage) / 100 
        if (available >= allowedPercent):
            return True
        else:
            return False

    def doSnapshot(self):
        self.deleteExpiredSnapshots()
        if self.capacityOk():
            self.resume = True
        else:
            self.resume = False

        if self.resume:
            self.createHourlySnapshot()
            self.createDailySnapshot()
            self.createWeeklySnapshot()
            self.createMonthlySnapshot()
        else:
            for period in self.policy.keys():
                self.deleteSnapshot(period, self.getOldestSnapshot(period))
            if self.snapshotCount() > 0:
                self.doSnapshot()
            else:
                msg="Not enough disk space for snapshot operations"
                print(msg, file=sys.stderr)
                logging.error(msg)
                return 

def main():
    
    setup = Setup()

    setup.init()

    for bp in backupPoints:
        bp.doBackup()

    snapshoter = Snapshoter()
    snapshoting = snapshoter.isSupported()
    if snapshoting:
        snapshoter.doSnapshot()

    setup.finalize()

if __name__ == "__main__":
    main()
