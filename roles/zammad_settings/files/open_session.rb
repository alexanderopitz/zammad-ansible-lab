# Creates a short-lived API token and prints it on the last line.
abort 'The system setup is not completed.' unless Setting.get('system_init_done')

UserInfo.current_user_id = 1
# This user has no password and no email address, and is only active during a run.
user = User.find_or_initialize_by(login: 'zammad-as-code')
user.update!(firstname: 'Zammad', lastname: 'as Code', active: true, roles: Role.where(name: 'Admin'))
Token.where(user_id: user.id).destroy_all
token = Token.create!(
  action: 'api', persistent: true, user_id: user.id, name: 'zammad-as-code', expires_at: 1.hour.from_now,
  preferences: { permission: %w[admin.group admin.role] }
)
puts token.token
