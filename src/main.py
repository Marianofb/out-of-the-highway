#main.py
import database
import config
import seed_deliveries

if __name__ == '__main__':
    print('Conn: ', database.get_connection('CLIENT_DATABASE_URL'))
    print('Hello Docker, says main.py')  
    #seed_deliveries.seed(total_trips=10, total_deliveries_per_trip=10, clonfict_key=config.conflict_key_deliveries)