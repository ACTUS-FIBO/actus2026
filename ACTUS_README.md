## Installing ACTUS

### Installing the ACTUS server

There is a useful [ACTUS quick-start guide](https://documentation.actusfrf.org/docs/quickstart) that covers (almost) everything you need. There may be some hiccups however...

  1. Clone the repo, as a sibling to your `actus2026` sandbox:

         git clone https://github.com/actusfrf/actus-docker-networks

  2. **If you are running on Linux** (*Windows and Mac should not have this issue*), find the docker YAML file, `quickstart-docker-actus-rf20.yml`, and add `extra_hosts` parameters to the configurations for both `actus-riskserver-ce` and `actus-server-rf20`, like this:

         actus-riskserver-ce:
            image: actusfrf/actus-riskserver-ce:v1.1.1.build1
            ports:
              - "8082:8082"
            depends_on:
              - mongodb
            extra_hosts:
              - "host.docker.internal:host-gateway"
            networks:
              - actus-network
        
         actus-server-rf20:
            image: actusfrf/actus-server-rf20:v1.1.1.build1
            ports:
              - "8083:8083"
            extra_hosts:
              - "host.docker.internal:host-gateway"
            networks:
              - actus-network
        
  3. There are two versions of the docker command:

      - On Windows or Mac, you can try the statement described in the quick-start guide:

            sudo docker compose -f quickstart-docker-actus-rf20.yml -p quickstart-docker-actus-rf20 up

      - On Linux, you probably have the older version of docker, so try this (with the hyphen in `docker-compose`) instead:

            sudo docker-compose -f quickstart-docker-actus-rf20.yml -p quickstart-docker-actus-rf20 up

     Either way, *if all goes well*, you should find a log statement something like the following somewhere among all the verbiage that belches forth:

        org.actus.risksrv3.Risksrv3Application   : Started Risksrv3Application in x.xxx seconds 

  4. Shakedown cruise:  Follow the steps in the [quick-start guide](https://documentation.actusfrf.org/docs/quickstart) for "**Populating the Risk Factor Database**" and "**Running a Sample ACTUS Simulation**" to confirm that everything is running smoothly. 

  5. Cleanup: *Assuming* the shakedown cruise went well, find the name of your MongoDB container from the docker process table, and then clean up all the shakedown entries by dropping the relevant mongodb database: 
```
        $ sudo docker ps 
        CONTAINER ID   IMAGE                                        COMMAND                  CREATED         STATUS         PORTS                                             NAMES
        b4345098e8b8   actusfrf/actus-riskserver-ce:v1.1.1.build1   "/__cacert_entrypoin…"   8 minutes ago   Up 8 minutes   0.0.0.0:8082->8082/tcp, [::]:8082->8082/tcp       quickstart-docker-actus-rf20_actus-riskserver-ce_1
        26cd9f03644f   actusfrf/actus-server-rf20:v1.1.1.build1     "/__cacert_entrypoin…"   8 minutes ago   Up 8 minutes   0.0.0.0:8083->8083/tcp, [::]:8083->8083/tcp       quickstart-docker-actus-rf20_actus-server-rf20_1
        f5fdbb7e1cbd   mongodb/mongodb-community-server:6.0-ubi8    "python3 /usr/local/…"   8 minutes ago   Up 8 minutes   0.0.0.0:27018->27017/tcp, [::]:27018->27017/tcp   quickstart-docker-actus-rf20_mongodb_1
```
        sudo docker exec -it quickstart-docker-actus-rf20_mongodb_1 mongosh --port 27017 --eval "db.getSiblingDB('actus').dropDatabase()"


### Installing the Awesome ACTUS python package

ACTUS has its own Python wrapper, the [Awesome Actus Library](https://documentation.actusfrf.org/docs/category/awesome-python-library). This is available via PyPl (pip). 

On Debian Linux, system-wide installation of pip packages is strongly discouraged.  The correct method is to install pip resources within a Python virtual environment. 

  1. Create a project directory.  Call it `~/Projects/actus` to be specific:

         mkdir -p ~/Projects/actus
         cd ~/Projects/actus

  2. Within the project directory root, create a virtual environment and activate it:

         python3 -m venv .venv
         source .venv/bin/activate

  3. Within the activated venv -- your prompt should show a `(.venv)` prefix -- install the Awesome Actus Library:

         ./.venv/bin/pip3 install awesome-actus-lib

  4. Run `python3` and import the Awesome Actus Library (AAL) (note the underscores instead of hyphens):

         >>> import awesome_actus_lib as aal

  5. If you want to run AAL in a Jupyter Notebook, you need to install jupyter within the virtual enviroment, and register the virtual environment as a kernel candidate (be careful to then choose that new kernel in the Jupyter dropdown):

         ./.venv/bin/pip3 install ipykernel
         python3 -m ipykernel install --user --name=actus_venv_kernel --display-name="ACTUS Jupyter"
