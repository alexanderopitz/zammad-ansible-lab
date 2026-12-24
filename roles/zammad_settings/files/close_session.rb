UserInfo.current_user_id = 1
user = User.find_by(login: 'zammad-as-code')
if user
  Token.where(user_id: user.id).destroy_all
  user.update!(active: false)
end
