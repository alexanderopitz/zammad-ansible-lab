# The Ansible control node, so that nothing has to be installed on your computer.
FROM python:3.15-slim
RUN apt-get update \
  && apt-get install -y --no-install-recommends openssh-client git shellcheck \
  && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements.yml /tmp/
RUN pip install --no-cache-dir -r /tmp/requirements.txt \
  && ansible-galaxy collection install --no-deps -r /tmp/requirements.yml
COPY lab/control-entrypoint.sh /usr/local/bin/
ENTRYPOINT ["bash", "/usr/local/bin/control-entrypoint.sh"]
WORKDIR /work
# Ansible ignores ansible.cfg in a world-writable directory unless it is named explicitly.
# PYTHONWARNINGS hides deprecation notes of libraries that Ansible uses.
ENV PYTHONWARNINGS=ignore ANSIBLE_CONFIG=/work/ansible.cfg ANSIBLE_INVENTORY=/work/lab/inventory/hosts.yml ANSIBLE_FORCE_COLOR=1
CMD ["sleep", "infinity"]
