from sqlalchemy import Column, Text, Integer, Boolean, ForeignKey, UniqueConstraint 
from sqlalchemy.orm import validates
from database import Base

class Device(Base):
    __tablename__ = "device"
    serial_number = Column(Text, primary_key=True)
    model = Column(Text)
    windows_version = Column(Text)
    windows_edition = Column(Text)
    project_id = Column(Integer, ForeignKey("project.id"))
    last_seen = Column(Text)


class Project(Base):
    __tablename__ = "project"
    #apprently this will auto increment because it is int and primary key however
    id = Column(Integer, primary_key=True)
    name = Column(Text, unique=True)
    api_key_hash = Column(Text, unique=True) 
    
class Install_Step(Base):
    __tablename__ = "install_step"
    id = Column(Integer, primary_key=True)
    serial_number = Column(Text, ForeignKey("device.serial_number"))
    app_name =  Column(Text)
    status =  Column(Text)
    log_path =  Column(Text)
    started_at = Column(Text)
    finished_at = Column(Text, nullable=True)
    timestamp =  Column(Text)
    
class Project_App(Base):
    __tablename__= "project_app"
    __table_args__= (UniqueConstraint("project_id", "app_name"),)
    #id will auto increment
    id =  Column(Integer, primary_key=True)
    project_id =  Column(Integer, ForeignKey("project.id"))
    app_name =  Column(Text)
    install_command =  Column(Text)
    critical =  Column(Boolean)
    install_order =  Column(Integer)
    
class Admins(Base):
    __tablename__="admin"
    #ID will auto increment and the email will be unique
    id = Column(Integer, primary_key=True)
    first_name = Column(Text)
    last_name = Column(Text)
    email = Column(Text, unique=True)
    @validates("email")
    def uppercaseEmail(self,key,value):
        return value.strip().upper()
    password_hash = Column(Text)
    refresh_hash = Column(Text, nullable=True)     
    expires_at = Column(Text, nullable=True) 
    