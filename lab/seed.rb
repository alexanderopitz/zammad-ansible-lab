# Fictional demo data only.
UserInfo.current_user_id = 1

# Finish the setup, so that Zammad's health check covers everything.
unless Setting.get('system_init_done')
  password = "Lab-#{SecureRandom.alphanumeric(16)}"
  User.create!(
    login: 'admin@example.com', email: 'admin@example.com', password: password,
    firstname: 'Demo', lastname: 'Admin', roles: Role.where(name: %w[Admin Agent]),
    group_names_access_map: { Group.first.name => 'full' }, # to see the demo ticket
    preferences: { intro: true } # skips the introduction
  )
  Setting.set('system_init_done', true)
  puts "Administrator: admin@example.com, password: #{password}"
end

customer = User.find_by(login: 'customer@example.com') || User.create!(
  login: 'customer@example.com', email: 'customer@example.com',
  firstname: 'Demo', lastname: 'Customer', roles: Role.where(name: 'Customer')
)
ticket = Ticket.create!(
  title: 'Restore me', group: Group.first, customer: customer,
  state: Ticket::State.find_by(name: 'open'), priority: Ticket::Priority.find_by(name: '2 normal')
)
article = Ticket::Article.create!(
  ticket: ticket, body: 'This ticket must survive updates, rollbacks and restores.', internal: true,
  type: Ticket::Article::Type.find_by(name: 'note'), sender: Ticket::Article::Sender.find_by(name: 'Agent')
)
Store.create!(
  object: 'Ticket::Article', o_id: article.id, filename: 'proof.txt',
  data: 'attachment content', preferences: { 'Content-Type' => 'text/plain' }
)
puts "Created ticket #{ticket.id}"
