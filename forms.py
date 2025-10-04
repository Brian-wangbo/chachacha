from flask_wtf import FlaskForm
from wtforms import StringField, PasswordField, BooleanField, SubmitField
from wtforms.validators import DataRequired, Email, Length, Regexp, ValidationError

class LoginForm(FlaskForm):
    """管理员登录表单"""
    username = StringField('用户名', validators=[
        DataRequired(message='用户名不能为空'),
        Length(1, 64, message='用户名长度必须在1-64个字符之间')
    ])
    password = PasswordField('密码', validators=[
        DataRequired(message='密码不能为空')
    ])
    remember_me = BooleanField('记住我')
    submit = SubmitField('登录')


class QueryForm(FlaskForm):
    """风险查询表单"""
    name = StringField('姓名', validators=[
        DataRequired(message='姓名不能为空'),
        Length(2, 20, message='姓名长度必须在2-20个字符之间'),
        Regexp(r'^[\u4e00-\u9fa5]+$', message='姓名必须为中文')
    ])
    
    id_card = StringField('身份证号', validators=[
        DataRequired(message='身份证号不能为空'),
        Length(18, 18, message='身份证号必须为18位'),
        Regexp(r'^\d{17}[\dXx]$', message='身份证号格式不正确')
    ])
    
    mobile = StringField('手机号', validators=[
        DataRequired(message='手机号不能为空'),
        Length(11, 11, message='手机号必须为11位'),
        Regexp(r'^1[3-9]\d{9}$', message='手机号格式不正确')
    ])
    
    submit = SubmitField('立即查询')
    
    def validate_id_card(self, field):
        """身份证号码验证"""
        # 这里可以添加更复杂的身份证号验证逻辑
        id_card = field.data
        
        # 简单验证：检查前17位是否为数字，最后一位是数字或X/x
        if not (id_card[:-1].isdigit() and (id_card[-1].isdigit() or id_card[-1].upper() == 'X')):
            raise ValidationError('身份证号格式不正确')
            
        # 可以添加更复杂的校验，如地区码、出生日期、校验码等


class SearchForm(FlaskForm):
    """后台查询记录搜索表单"""
    keyword = StringField('关键词', validators=[Length(0, 64)])
    submit = SubmitField('搜索') 