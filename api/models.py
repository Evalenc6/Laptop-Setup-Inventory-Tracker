from sqlalchemy import Column, Text, Integer, Boolean, ForeignKey 
from database import Base

class device(Base):
    __tablename__ = "device"
    serial_number = Column(Text, primary_key=True)
    device_type = Column(Text)
    windows_version = Column(Text)
    project_id = Column(Integer, ForeignKey("project.name"))
    last_seen = Column(Text)


class Project(Base):
    __tablename__ = "project"
    id = Column(Integer, primary_key=True)
    name = Column(Text)
    api_key_hash = Column(Text, unique=True) 
    
class Install_Step(Base):
    __tablename__ = "install_step"
    id = Column(Integer, primary_key=True)
    serial_number = Column(Text, ForeignKey="device.serial_number")
    app_name =  Column(Text)
    status =  Column(Text)
    log_path =  Column(Text)
    timestamp =  Column(Text)
    
class Project_App(Base):
    __tablename__= "project_app"
    id =  Column(Integer, primary_key=True)
    project_id =  Column(Integer, ForeignKey="project.id")
    app_name =  Column(Text, unique=True)
    install_command =  Column(Text)
    critical =  Column(Boolean)
    order =  Column(Integer)
    
class Admins(Base):
    __tablename__="admin"
    user_ID = Column(Text, primary_key=True)
    first_name = Column(Text)
    last_name = Column(Text)
    email = Column(Text)
    api_key_hash = Column(Text, unique=True)
    